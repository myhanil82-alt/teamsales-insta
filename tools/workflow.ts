import { defineDurable } from "@zapier/zapier-durable";
import { createZapierSdk } from "@zapier/zapier-sdk";
import { z } from "zod";
import { QUEUE, REELS } from "./lib/queue.ts";

const sdk = createZapierSdk();

const IG_APP_KEY = "InstagramBusinessCLIAPI";
const IG_CONNECTION = "instagram_teamsales";
const IG_PAGE_ID = "17841464260773126"; // 팀 세일즈파트너

const BASE = "https://raw.githubusercontent.com/myhanil82-alt/teamsales-insta/main/posts";
const find = (slot: string) => {
  const row = QUEUE.find((r) => r[0] === slot);
  if (!row) return undefined;
  const [s, n, caption] = row;
  return { slot: s, caption, images: Array.from({ length: n }, (_, i) => `${BASE}/${s}/${i + 1}.jpg`) };
};

const REEL_BASE = "https://raw.githubusercontent.com/myhanil82-alt/teamsales-insta/main/reels";
const findReel = (date: string) => {
  const row = REELS.find((r) => r[0] === date);
  return row ? { video: `${REEL_BASE}/${row[0]}.mp4`, caption: row[1] } : undefined;
};

const GRAPH = "https://graph.facebook.com/v21.0/" + IG_PAGE_ID;
const STORY_BASE = "https://raw.githubusercontent.com/myhanil82-alt/teamsales-insta/main/stories";

const InputSchema = z
  .object({
    dryRun: z.boolean().nullable().optional(),
    storyTest: z.boolean().nullable().optional(),
    date: z.string().nullable().optional(),
  })
  .loose();

const workflow = defineDurable({
  name: "teamsales-insta-daily-posts",
  inputSchema: InputSchema,
  run: async (ctx, rawInput) => {
    const input = InputSchema.parse(rawInput ?? {});
    const dryRun = input.dryRun ?? false;

    const today = await ctx.step("get-seoul-date", async () =>
      new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul" }).format(new Date()),
    );
    const date = input.date ?? today;

    const morning = find(`${date}-am`);
    const evening = find(`${date}-pm`);
    const reel = findReel(date);
    if (!morning && !evening && !reel) {
      return { skipped: true, reason: "no-posts-for-date", date };
    }

    const publishPhotos = (name: string, post: { images: string[]; caption: string }) =>
      ctx.step({
        name,
        maxAttempts: 3,
        retryDelaySeconds: 60,
        run: async () =>
          sdk.runAction({
            appKey: IG_APP_KEY,
            actionType: "write",
            actionKey: "publish_media_v2",
            connection: IG_CONNECTION,
            inputs: { instagramPageId: IG_PAGE_ID, media: post.images, caption: post.caption },
          }),
      });

    const igPost = (name: string, url: string, qs: Record<string, string>) =>
      ctx.step({
        name,
        maxAttempts: 3,
        retryDelaySeconds: 60,
        run: async () =>
          sdk.runAction({
            appKey: IG_APP_KEY,
            actionType: "write",
            actionKey: "_zap_raw_request",
            connection: IG_CONNECTION,
            inputs: { method: "POST", url, querystring: qs, fail_on_errors: "true" },
          }),
      });

    // 카드뉴스 표지를 스토리로도 올림. 실패해도 본 게시는 계속 진행.
    const publishStory = async (tag: string, slot: string, publish: boolean) => {
      try {
        const c: any = await igPost(`create-story-${tag}`, `${GRAPH}/media`, {
          media_type: "STORIES",
          image_url: `${STORY_BASE}/${slot}.jpg`,
        });
        const r0 = c?.data?.[0];
        const id = r0?.response?.data?.id ?? r0?.body?.id ?? r0?.id;
        if (!id) return { story: "no-container", status: r0?.response?.status ?? null };
        if (!publish) return { story: "container-only", id };
        const p: any = await igPost(`publish-story-${tag}`, `${GRAPH}/media_publish`, { creation_id: String(id) });
        return { story: "published", id: p?.data?.[0]?.response?.data?.id ?? p?.data?.[0]?.body?.id ?? null };
      } catch (e) {
        return { story: "failed", error: String(e) };
      }
    };

    if (input.storyTest && morning) {
      return { storyTest: await publishStory("test", morning.slot, false) };
    }

    // 08:00 카드뉴스(딜러용)
    let morningResult: unknown = null;
    if (morning) {
      morningResult = dryRun
        ? { dryRun: true, slot: morning.slot, images: morning.images.length }
        : await publishPhotos("publish-morning-post", morning);
      if (!dryRun) await publishStory("morning", morning.slot, true);
    }

    // 12:30 릴스
    let reelResult: unknown = null;
    if (reel) {
      if (!dryRun) await ctx.wait("wait-until-noon-reel", 4.5 * 3600);
      reelResult = dryRun
        ? { dryRun: true, video: reel.video }
        : await ctx.step({
            name: "publish-noon-reel",
            maxAttempts: 3,
            retryDelaySeconds: 120,
            run: async () =>
              sdk.runAction({
                appKey: IG_APP_KEY,
                actionType: "write",
                actionKey: "publish_video",
                connection: IG_CONNECTION,
                inputs: { instagramPageId: IG_PAGE_ID, video: reel.video, caption: reel.caption },
              }),
          });
    }

    // 20:00 카드뉴스(손님용)
    let eveningResult: unknown = null;
    if (evening) {
      if (!dryRun) await ctx.wait("wait-until-evening", (reel ? 7.5 : 12) * 3600);
      eveningResult = dryRun
        ? { dryRun: true, slot: evening.slot, images: evening.images.length }
        : await publishPhotos("publish-evening-post", evening);
      if (!dryRun) await publishStory("evening", evening.slot, true);
    }

    return { date, morning: morningResult, reel: reelResult, evening: eveningResult };
  },
});

export default workflow;
