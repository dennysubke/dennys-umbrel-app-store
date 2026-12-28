# 8mb.local on Umbrel

A local video compressor for fitting clips into upload limits

For noncommercial use only under CC BY-NC 4.0. Open the app through Umbrel, select a video and choose a size or bitrate. Choose H.264 (CPU) and MP4 for a first run. Download the result before cleanup. The upstream container version for release v144.0.1 is 144.0.1.0.

The CPU profile exposes no GPU, host folders or network listener outside the Umbrel proxy. Use small clips first. Keep original media elsewhere. File retention defaults to one hour. The package limits individual uploads to 1024 MB and starts with one worker. Browser and proxy limits can be lower.

Settings and history live in data/state. The internal Redis queue uses data/redis. Stop processing, drain the queue and stop the app before backing up all four data directories. Restore them together. Uploads and outputs contain private media and are subject to cleanup.
