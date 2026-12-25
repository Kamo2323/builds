import puppeteer from "puppeteer-core";
import fs from "node:fs";
import { spawn } from "node:child_process";
import { once } from "node:events";
const [name = "proof", w = "960", samples = "1", ...list] =
  process.argv.slice(2);
const browser = await puppeteer.launch({
  executablePath:
    process.env.CHROME_PATH ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
  args: [
    "--enable-gpu",
    "--use-angle=metal",
    "--allow-file-access-from-files",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
  ],
});
try {
  const page = await browser.newPage();
  page
    .on("console", (m) => console.log(m.text()))
    .on("pageerror", console.error);
  await page.goto("file://" + process.cwd() + "/index.html?w=" + w);
  await page.waitForFunction("window.renderFrame||window.fail", {
    timeout: 60000,
  });
  if (await page.evaluate(() => window.fail)) throw Error("load failed");
  const movie = list[0] === "movie";
  const frames = movie
    ? Array.from(
        { length: (+list[2] || 1725) - (+list[1] || 0) },
        (_, i) => (i + (+list[1] || 0)) / 30,
      )
    : list.map(Number);
  let enc;
  if (movie)
    enc = spawn(
      "ffmpeg",
      [
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "image2pipe",
        "-framerate",
        "30",
        "-vcodec",
        "mjpeg",
        "-i",
        "-",
        "-vf",
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "16",
        "-threads",
        "4",
        name + ".mp4",
      ],
      { stdio: ["pipe", "inherit", "inherit"] },
    );
  let now = Date.now(),
    i = 0;
  for (let time of frames) {
    const buf = Buffer.from(
      await page.evaluate((t, s) => window.renderFrame(t, s), time, +samples),
      "base64",
    );
    if (movie) {
      if (!enc.stdin.write(buf)) await once(enc.stdin, "drain");
    } else fs.writeFileSync(name + time + ".jpg", buf);
    if (++i % 30 === 0 || i === frames.length)
      console.log(i, ((Date.now() - now) / 1000).toFixed(1), time);
  }
  if (enc) {
    enc.stdin.end();
    if ((await once(enc, "exit"))[0]) throw Error("encoding");
  }
} finally {
  await browser.close();
}
