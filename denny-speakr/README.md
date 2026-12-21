# Speakr on Umbrel

[Speakr](https://murtaza-nasir.github.io/speakr/) turns meetings, interviews and voice memos into searchable transcripts. This package runs multilingual Whisper Base on the CPU of your Umbrel. No separate transcription account, API key or GPU is required.

## Your first recording

1. Open Speakr from the Umbrel dashboard. The usual address is [https://umbrel.local:18953](https://umbrel.local:18953). Use the actual hostname of your Umbrel and trust its local certificate authority on the device you record from.
2. Keep Umbrel login enabled. Sign in to Speakr with **admin@example.com** and the **app password shown by Umbrel**. The address identifies the local administrator. You do not need a mailbox to sign in. The installer only creates an account if the user table is empty.
3. Choose **New recording**. Allow microphone access or upload an audio or video file. For a first test, try a short voice memo. Speakr can detect the language, or you can select it yourself.
4. Open the finished recording. Listen back, edit the transcript, add personal notes or download the text. Video uploads keep the extracted audio by default. Keep your original video separately.

The first start needs internet access to download about 153 MB from Hugging Face and PyPI in addition to the container image. Subsequent starts reuse the verified cache. The CPU processes one transcription at a time. Speakr sends longer recordings in parts so an hour-long interview can take some time on a small computer.

## Optional models

For **summaries and chat**, open **Admin → System settings → Language models → Add model**. Enter the OpenAI-compatible base URL of a service reachable from Speakr, its exact model name and a key if required. For a local Ollama server, use its LAN address with port 11434 and the path `/v1`. Select a model already installed in Ollama. Save the profile, assign it to **Text** and test a short recording. Chat inherits that model unless you assign a separate one. Enable **Auto-summarize** in your account if you want summaries for future recordings.

For **speaker separation**, add a compatible service such as WhisperX under **Admin → System settings → Transcription models**. The bundled engine returns timestamped speech without distinguishing people. Leave speaker detection off with this engine. Speakr Lite supports text search and omits the large local semantic search dependencies.

The default transcription service has no internet access. If you choose another transcription server, it receives the audio. A language model can receive transcripts, notes and prompts. Only connect providers you trust. Self-registration and public share links start disabled. The Umbrel login also applies to the API and shared URLs. Get permission from participants before recording them.

## Storage and recovery

Stop Speakr and back up **data/instance** and **data/uploads** together. They hold the SQLite database, signing key, user accounts, transcripts, notes, attachments and audio. Protect these copies. Credentials for models you add through the admin page can be stored in the database in plain text. A restore keeps the credentials you last used in Speakr.

Only **data/models** is excluded from app backups. On startup the downloader checks each file against a pinned SHA-256 digest and replaces missing or corrupt files. If setup fails, check access to Hugging Face and PyPI and restart the app. Moving app storage in Umbrel moves all three folders.

## Package details

The web app and CPU service share the pinned [Speakr 0.12.8 Lite image](https://hub.docker.com/r/learnedmachine/speakr/tags?name=0.12.8-lite) on AMD64 and ARM64. Only the Umbrel proxy publishes a port. A separate offline process creates the administrator. The downloader has no access to recordings. The transcription worker loads [pywhispercpp 1.5.1](https://pypi.org/project/pywhispercpp/1.5.1/) and [Whisper Base](https://huggingface.co/ggerganov/whisper.cpp/blob/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin) from read-only storage and decodes each request in temporary memory.

[Speakr source and AGPL-3.0 license](https://github.com/murtaza-nasir/speakr/tree/v0.12.8) · [Whisper](https://github.com/openai/whisper) · [whisper.cpp](https://github.com/ggml-org/whisper.cpp) · [Model setup](https://murtaza-nasir.github.io/speakr/admin-guide/model-configuration/) · [Package support](https://github.com/dennysubke/dennys-umbrel-app-store/issues)
