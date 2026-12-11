import { defineDurable } from "@zapier/zapier-durable";
import { createZapierSdk } from "@zapier/zapier-sdk";
import { z } from "zod";
import { QUEUE } from "./lib/queue.ts";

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

const InputSchema = z
  .object({
    dryRun: z.boolean().nullable().optional(),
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
    if (!morning && !evening) {
      return { skipped: true, reason: "no-posts-for-date", date };
    }

    let morningResult: unknown = null;
    if (morning) {
      morningResult = dryRun
        ? { dryRun: true, slot: morning.slot, images: morning.images.length }
        : await ctx.step({
            name: "publish-morning-post",
            maxAttempts: 3,
            retryDelaySeconds: 60,
            run: async () =>
              sdk.runAction({
                appKey: IG_APP_KEY,
                actionType: "write",
                actionKey: "publish_media_v2",
                connection: IG_CONNECTION,
                inputs: { instagramPageId: IG_PAGE_ID, media: morning.images, caption: morning.caption },
              }),
          });
    }

    if (!evening) {
      return { date, morning: morningResult, evening: null };
    }

    if (!dryRun) {
      await ctx.wait("wait-until-evening", 12 * 3600);
    }

    const eveningResult = dryRun
      ? { dryRun: true, slot: evening.slot, images: evening.images.length }
      : await ctx.step({
          name: "publish-evening-post",
          maxAttempts: 3,
          retryDelaySeconds: 60,
          run: async () =>
            sdk.runAction({
              appKey: IG_APP_KEY,
              actionType: "write",
              actionKey: "publish_media_v2",
              connection: IG_CONNECTION,
              inputs: { instagramPageId: IG_PAGE_ID, media: evening.images, caption: evening.caption },
            }),
        });

    return { date, morning: morningResult, evening: eveningResult };
  },
});

export default workflow;
