# UKLynk presentation video: overlay guide

The base video is **1920 × 1080, 30 fps, 15:45 long, silent**. Each section has empty framed boxes, called **slots**. Put your camera recording or screen recording on top of a slot so it fills the box exactly.

```
UKLynk_presentation_base_FULL.mp4   the whole video, all 17 sections joined
segments/01_title.mp4 ... 17_thanks.mp4   each section as its own clip
previews/*.png                      a still image of each section
```

**Tip:** use the clips in `segments/` instead of the full video. Each clip is one section, so you can lengthen or shorten it to match how long the person talks. To lengthen a clip, use **freeze frame** on its last frame; the slide doesn't move after its first few seconds.

## Sections and timing

| # | Clip | Starts at (full video) | Length | Layout | Who | What goes in the slots |
|---|---|---|---|---|---|---|
| 01 | title | 0:00 | 0:10 | Title | none | none (animated title only) |
| 02 | team | 0:10 | 0:30 | Grid | All 3 | Each member's camera, one per box |
| 03 | overview | 0:40 | 0:50 | Talk | Member 1 | Camera |
| 04 | architecture | 1:30 | 1:15 | Talk | Member 1 | Camera (the diagram animates itself) |
| 05 | vpc | 2:45 | 0:45 | Talk | Member 2 | Camera |
| 06 | vpc_demo | 3:30 | 1:30 | Screen | Member 2 | Screen recording + camera |
| 07 | rds | 5:00 | 0:45 | Talk | Member 2 | Camera |
| 08 | rds_demo | 5:45 | 1:15 | Screen | Member 2 | Screen recording + camera |
| 09 | s3_iam | 7:00 | 0:45 | Talk | Member 3 | Camera |
| 10 | s3_demo | 7:45 | 1:15 | Screen | Member 3 | Screen recording + camera |
| 11 | ec2 | 9:00 | 0:45 | Talk | Member 1 | Camera |
| 12 | ec2_demo | 9:45 | 1:15 | Screen | Member 1 | Screen recording + camera |
| 13 | app_demo | 11:00 | 2:00 | Screen | Member 1 | Screen recording + camera |
| 14 | testing | 13:00 | 0:45 | Talk | Member 3 | Camera |
| 15 | cost | 13:45 | 0:40 | Talk | Member 3 | Camera |
| 16 | challenges | 14:25 | 0:50 | Talk | Member 3 | Camera |
| 17 | thanks | 15:15 | 0:30 | Grid | All 3 | Each member's camera, one per box |

Who presents what: **Member 1** (Leader, EC2): overview, architecture, EC2, EC2 demo, app demo. **Member 2** (VPC, RDS): VPC, VPC demo, RDS, RDS demo. **Member 3** (S3, IAM): S3/IAM, S3 demo, testing, cost, challenges. All three present, as the brief requires.

## Where each slot is (in pixels)

Every slot also shows its size and position in small grey text inside the box.

| Layout | Slot | Size (W × H) | Top-left (x, y) |
|---|---|---|---|
| Talk | Camera | 608 × 342 | 1216, 120 |
| Screen | Screen recording | 1344 × 756 | 64, 112 |
| Screen | Camera | 416 × 234 | 1440, 112 |
| Grid | Member 1 camera | 640 × 360 | 296, 176 |
| Grid | Member 2 camera | 640 × 360 | 984, 176 |
| Grid | Member 3 camera | 640 × 360 | 640, 612 |

All slots are **16:9**, so a normal webcam or 1080p screen recording fits with no cropping. Only the size changes.

## How to overlay in CapCut (desktop)

1. Create a new **16:9** project and drag a clip from `segments/` (or the full video) onto the main track.
2. Drag your camera or screen recording onto the track **above** it.
3. Select the recording → **Video → Basic → Transform**. In the preview, drag the corners until it covers the slot's coloured corner marks. Or type the scale so its width matches the slot width in the table above (for example 608 px wide = **31.7 %** of 1920).
4. Optional: in **Basic**, set rounded corners (**Mask → Rectangle**, round about 18) to match the slot's rounded frame.
5. Add your voice from the recording. The base video is silent.
6. **Export** at 1080p, 30 fps, then upload to YouTube.

The same steps work in Premiere Pro, DaVinci Resolve and Canva: put the base clip on the bottom track and your recording on the track above it, then scale and position it over the slot.

**Scale shortcut** (your recording at 1920 × 1080 → slot):

| Slot width | Scale |
|---|---|
| 1344 (screen) | 70 % |
| 640 (grid camera) | 33.3 % |
| 608 (talk camera) | 31.7 % |
| 416 (screen-layout camera) | 21.7 % |

## Changing names, text or timing

The names show as **Member 1–3**. To use your real names, edit `source/video_config.json` (the `members` list, and any slide text or `seconds`), then re-render:

```
pip install pillow imageio-ffmpeg
python make_video.py
```

Run it inside the `source` folder. Rendering takes about 4 minutes.
