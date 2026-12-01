# নতুন ভিডিও বানানোর ধরন — New video pipeline

> ⚠️ আজ রাতের স্কুলের ভিডিও (৩০ নভেম্বর, রাত ১০টা) এখনো পুরনো পদ্ধতিতেই
> বানানো হচ্ছে। এই নতুন ধরন শুরু হবে **পরের ভিডিও থেকে**।

## Overview — ৪টা ধাপ

```
1. ZIP বানাও (pack)      2. Claude-কে দাও         3. GitHub-এ পাঠাও
   pack_project.py          ZIP + PROMPT.md          scenes ZIP খুলে
   BRIEF + audio +          Claude সিনের HTML        projects/<name>/ এ
   music + sfx + refs       ফাইলগুলো বানিয়ে        রেখে push করো
                            আরেকটা ZIP ফেরত দেবে
                                        │
                                        ▼
                              4. GitHub Actions রেন্ডার করবে
                                 render-project.yml
                                 MP4 বানিয়ে repo-তে ফিরিয়ে দেবে
```

## Step 1 — ZIP বানানো (Pack)

```bash
cd workspace/github-repo/crazy-moments-videos
python3 pack_project.py ~/workspace/<project-dir> \
    --cast-pattern '_rahat:rahat,_sumon:sumon' \
    --durations s6:15,ending:10
```

এতে `<project-name>-pack.zip` তৈরি হয়। ZIP-এর ভেতরে যা থাকে:

| ফাইল | কী |
|---|---|
| `BRIEF.md` | প্রজেক্টের ব্রিফ — চরিত্র, সিন, ডায়ালগ (যেমন আছে তেমন) |
| `PROMPT.md` | Claude-এর জন্য প্রম্পট — ব্রিফ + HTML ফরম্যাটের নিয়ম + প্রতিটা সিনের মুখ-টাইমিং (CH) |
| `build.json` | সিনের তালিকা, দৈর্ঘ্য, মিউজিকের শুরু, ডায়ালগের সময় (মিলিসেকেন্ডে) — এটাই GitHub workflow পড়ে ভিডিও বানায় |
| `audio/*.mp3` | ডায়ালগের লাইনগুলো (mix ফাইল থাকলে পার্ট-ফাইল বাদ যায়) |
| `music.wav` | ব্যাকগ্রাউন্ড মিউজিক (প্রজেক্টে থাকলে) |
| `sfx/*.wav` | সাউন্ড এফেক্ট (থাকলে) |
| `refs/*` | চরিত্রের রেফারেন্স ছবি (BRIEF.md-তে লেখা `workspace/user/files/...` ছবিগুলো) |

PROMPT.md আর build.json ZIP-এর পাশেও আলাদা ফাইল হিসেবে সেভ হয়, যাতে
দেখে/বদলে নেওয়া যায়।

**সময় (timing) যেভাবে ধরা হয়:** প্রথম লাইন ৫০০ms-এ, পরের লাইন আগের
লাইন শেষের ১০০০ms পরে। কোনো লাইন সিনের দৈর্ঘ্য ছাড়িয়ে গেলে pack করার
সময় WARNING দেখাবে — তখন `--durations s6:15` দিয়ে সিন লম্বা করো, অথবা
build.json-এ `start_ms` বদলাও। **build.json আর PROMPT.md-এর CH একসাথে
বদলাতে হয়** — নাহলে মুখের নড়াচড়া আর আওয়াজ মিলবে না।

প্রজেক্টে আগে থেকে `build.json` থাকলে packer সেটাই ব্যবহার করে
(নতুন করে বানায় না)। ডায়ালগের ক্রম ভুল মনে হলে
`--order s6:s6a,s6cheer,s6b,s6c,s6laugh` দিয়ে ঠিক করে দাও —
pack করার সময় প্রতি সিনের ক্রম ছাপা হয়, মিলিয়ে নাও।

## Step 2 — Claude-কে দেওয়া

1. Claude-এর চ্যাট (https://claude.ai/chat/a49853fc-8061-402a-b341-83c484ac5d3b)
   খুলে `<project-name>-pack.zip` আপলোড করো।
2. PROMPT.md-এর লেখাটা মেসেজ হিসেবে দাও।
3. Claude প্রতিটা সিনের জন্য একটা করে HTML ফাইল বানাবে আর **একটা ZIP**
   ফেরত দেবে, যার ভেতরে শুধু এই ফাইলগুলো থাকবে: `s1.html`, `s2.html`, …
   `s6.html`, `ending.html`।

## Step 3 — GitHub-এ পাঠানো

```bash
# repo-তে প্রজেক্ট ফোল্ডার বানাও
mkdir -p projects/<name>/scenes
# Claude-এর ZIP খুলে সিনগুলো রাখো
unzip <claude-scenes.zip> -d projects/<name>/scenes/
# অডিও/মিউজিক/ব্রিফ/build.json কপি করো (pack ZIP থেকে বা লোকাল প্রজেক্ট থেকে)
cp ~/workspace/<project-dir>/audio/*.mp3 projects/<name>/audio/   # (audio/ বানিয়ে)
cp ~/workspace/<project-dir>/music.wav projects/<name>/            # (থাকলে)
cp -r ~/workspace/<project-dir>/sfx projects/<name>/              # (থাকলে)
cp <project-name>-build.json projects/<name>/build.json
cp ~/workspace/<project-dir>/BRIEF.md projects/<name>/
git add projects/<name>
git commit -m "Add <name> scenes + audio"
git push
```

push করলেই `.github/workflows/render-project.yml` চলবে। হাতে চালাতে
চাইলে: Actions → **Render project video** → Run workflow → project-এর
নাম দাও (যেমন `school-bhuter-bhoy`)।

## Step 4 — ভিডিও পাওয়া

- Workflow শেষ হলে MP4 দুই জায়গায় পাওয়া যায়:
  1. **Actions → ওই run → Artifacts** থেকে ডাউনলোড (`<name>-video`)
  2. **repo-তেই** — workflow MP4-টা `projects/<name>/<name>.mp4` হিসেবে
     commit করে ফেরত দেয়।
- ভিডিও দেখে ঠিক আছে কি না যাচাই করো (দৈর্ঘ্য, 1080×1920, সব ডায়ালগ
  আছে কি না, মাঝে ২ সেকেন্ডের বেশি ফাঁকা আছে কি না) — তারপর ইউটিউব/
  ফেসবুকে পোস্ট করো।

## Project layout (repo-তে)

```
crazy-moments-videos/
  pack_project.py                 ZIP বানানোর স্ক্রিপ্ট
  WORKFLOW.md                     এই ডক
  .github/workflows/
    render-tea-stall.yml          পুরনো (একটাই সিনের) workflow
    render-project.yml            নতুন — সব প্রজেক্টের জন্য
  tools/
    make_render_copy.py           সিনের timeline সরিয়ে render copy বানায়
    render_project.py             Playwright দিয়ে ফ্রেম রেন্ডার করে
    build_project.py              build.json পড়ে ffmpeg দিয়ে ভিডিও বানায়
  projects/<name>/
    BRIEF.md  build.json  audio/  music.wav  sfx/
    scenes/s1.html ... sN.html, ending.html
    scenes/s1-frames/ ...         (workflow রেন্ডার করে)
    scenes/s1.mp4 ...             (workflow বানায়)
    <name>.mp4                    শেষ ভিডিও (workflow commit করে)
```

## Open items — খোলা দুটো বিষয়

### (a) GitHub repo এখনো তৈরি হয়নি

`crazy-moments-videos` repo-টা **github.com-এ তোমাকে নিজে বানাতে হবে**,
আর Muse-এর GitHub App-কে access দিতে হবে
(https://github.com/apps/meta-muse-ai/installations/new)।
এখনো এটা হয়নি — GitHub App-এর কোনো repo access নেই (create/search
দুটোই 403 দেয়)। **এটা না হওয়া পর্যন্ত কিছু push করা যাবে না, আর
workflow-ও চলবে না।** Repo বানানো হলে `workspace/github-repo/
crazy-moments-videos/`-এর সবকিছু push করে দিলেই হবে।

### (b) Claude ZIP ফেরত দিতে পারবে কি না — এখনো পরীক্ষা হয়নি

Claude-এর ওয়েব চ্যাট ZIP ফাইল ফেরত দিতে পারে কি না, সেটা **পরীক্ষা
করা হয়নি**। পরীক্ষা করার নিয়ম:

1. ছোট একটা প্রজেক্টের pack ZIP (যেমন বুদ্ধিমান বন্ধুরটা) Claude
   চ্যাটে আপলোড করো।
2. PROMPT.md দিয়ে বলো: "সিনগুলোর HTML বানিয়ে একটা ZIP ফেরত দাও।"
3. দেখো Claude ZIP ফাইল দেয়, নাকি শুধু কোড লেখা মেসেজ দেয়।

**যদি ZIP না দেয় (fallback):** Claude HTML ফাইলগুলো একটা একটা করে
দেবে (মেসেজে কোড হিসেবে, বা ডাউনলোড লিংক হিসেবে)। তখন assistant
ফাইলগুলো `projects/<name>/scenes/`-এ সেভ করে নেবে (আগের পদ্ধতিতে
যেমন browser download থেকে নেওয়া হতো), তারপর আগের মতোই push করবে —
workflow-এর বাকিটা একই থাকবে। শুধু ZIP-এর ধাপটা হাতে করতে হবে।

## Notes

- Subtitle (লেখা) overlay: v1 workflow-এ নেই। যেসব প্রজেক্টে subtitle
  লাগবে (যেমন বুদ্ধিমান বন্ধু), সেগুলোর `titles/` PNG এখনো শুধু
  reference হিসেবে ZIP-এ যায় — overlay পরে যোগ করা যাবে।
- ফ্রেমের সাইজ: Playwright-এর ফ্রেম 1080×1920 হয়, তাই crop লাগে না।
  লোকাল CDP রেন্ডারারের ফ্রেম 1080×1783 হলে build স্ক্রিপ্ট নিজে
  `crop=1004:1783:38:0` লাগায় — দুই ক্ষেত্রেই ভিডিও 1080×1920 হয়।
- সিনের দৈর্ঘ্য: HTML-এর `// --- N-second timeline` লেখা থেকে নেওয়া
  হয় (ডিফল্ট 10s = 300 ফ্রেম)। সিন লম্বা করলে ওই লেখাটাও বদলাতে হয়।
- Join: সবসময় ffmpeg **concat FILTER + setsar=1** দিয়ে, re-encode
  করে। concat demuxer ব্যবহার করো না — ওটা AAC অডিও নষ্ট করে দেয়।
