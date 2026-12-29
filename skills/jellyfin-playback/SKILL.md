---
name: jellyfin-playback
description: Find out why Jellyfin video buffers, stutters, fails to start or looks bad, by checking the file, transcoding, hardware acceleration and network in order.
---

# Jellyfin playback

Goal: name the one part that can't keep up (file, server, network or player) with evidence, then fix that part.

Paths below are for the Debian/Ubuntu package. In Docker, logs are usually under `/config/log`, and `encoding.xml` under
`/config`. For an LXC on Proxmox, run commands with `pct exec <id> --`. Checks here are read-only unless marked.
Don't put film titles or login links in commits or shared documents.

## 1. Get the facts from a bad playback
Ask for, or find: the client (browser, TV, phone), the title, the quality setting, whether it is always bad or only at times, and
whether they are at home or away. The Playback Info panel in the player shows the play method and the reason for transcoding.

In `/var/log/jellyfin`, the newest `FFmpeg.*` log says what the server did:

| Log name | Meaning | Server load |
|---|---|---|
| none for that time | Direct play: the file is sent as it is | Very low |
| `FFmpeg.DirectStream-*`, `FFmpeg.Remux-*` | Video copied; container or audio changed | Low |
| `FFmpeg.Transcode-*` | Video re-encoded | High |

In the log, `-codec:v:0 copy` means the video was not re-encoded. `speed=` is the pace against real time: near or below `1x`, the
server is the bottleneck; well above it, look elsewhere. A log ending in an error explains playback that never starts.

## 2. Measure the file
`scripts/media_info.sh FILE [START_SECONDS] [LENGTH_SECONDS]` prints the formats, then average and peak bitrate over 6 s windows.
To run it without copying: `ssh host 'bash -s -- "/path/file.mkv"' < scripts/media_info.sh`.
- The network must beat the **peak**, not the average. 4K discs often average 50 Mbit/s with peaks near 70.
- It samples two minutes by default, so check a busy scene, or where the user saw it stall.

## 3. Common reasons for transcoding
- Picture-based subtitles (PGS, VobSub) may have to be burned in, which re-encodes the video. Test with subtitles off.
- The client can't play the video format: HEVC, 10-bit, HDR and Dolby Vision vary a lot between browsers and TVs.
- A quality or bitrate limit in the client or server is below the file's bitrate.
- Audio alone (DTS, TrueHD) normally leads to `DirectStream`, which is cheap. Don't treat it as the problem.

## 4. Is hardware acceleration real?
A setting is not proof. Compare `HardwareAccelerationType` in `/etc/jellyfin/encoding.xml` with what the driver can do:

    B=/usr/lib/jellyfin-ffmpeg; D=/dev/dri/renderD128
    $B/vainfo --display drm --device $D          # needs VAEntrypointVLD (decode) and EncSlice (encode) lines
    $B/ffmpeg -v error -init_hw_device vaapi=va:$D -f lavfi -i testsrc2=s=1920x1080:d=2 \
      -vf format=nv12,hwupload -c:v h264_vaapi -f null - ; echo "exit $?"

- `vainfo` listing only `VideoProc`, or a failed encode, means the setting can't work and transcodes will probably fail. This is
  what an NVIDIA card on the open `nouveau` driver looks like; it needs NVIDIA's own driver and NVENC.
- Run it as the `jellyfin` user as well: root can open devices that the service can't.
- For NVENC, use `nvidia-smi` and swap in `-c:v h264_nvenc` without the VAAPI options.
- No working hardware: set acceleration to None, so the CPU is used, and measure the speed before promising 4K. HDR to SDR also needs
  tone mapping, which is slow on a CPU.

## 5. Network
If the server is well above `1x` and playback still stalls, it is the network or the player. Compare the peak with the speed on the
path the client really uses, including any proxy, tunnel or relay. Use the `network-speed` skill for that.
Quick split: play the same title on the home LAN. Good there and bad away points to the network path.

## 6. Fix and confirm
- Prefer fixes in this order: avoid the transcode (client, subtitles, limits), fix the slow network leg, make hardware acceleration
  work, then lower the quality.
- Changing settings or restarting Jellyfin interrupts viewers: ask first, and check that nobody is watching.
- Confirm by playing the same scene again on the same client, then read the new log. Say what was watched and for how long.
