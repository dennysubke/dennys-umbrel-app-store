# Open Notebook on Umbrel

An AI research notebook for asking questions about your sources

Install Open Notebook from Denny’s Umbrel App Store and open it from your dashboard. Sign in with the app password shown by Umbrel. The workspace is shared by everyone with that password. The default port is `8502`.

## Connect a model

1. Open **Manage → Models**, choose a provider and click **Add Configuration**. For a hosted service, enter your API key. For the official Ollama app on the same Umbrel, choose **Ollama** and enter `http://ollama_ollama_1:11434` as its base URL. Download the models you want in Ollama first.
2. Click **Test**, then **Models**. Add a language model and an embedding model under their respective model types. Under **Default Model Assignments**, select them for chat and embeddings.
3. Create a notebook, add a PDF, web link or pasted text, and ask a question about it. For podcasts, configure a text-to-speech model in the speaker profile. Audio and video transcription uses a speech-to-text model.

Open Notebook stores source files and notebooks on your Umbrel. Model requests send the selected content to the configured provider. A local Ollama server can handle both chat and embeddings without a cloud account.

## Storage and backups

Stop the app before copying its entire `data/` directory. The `notebook/` subdirectory holds uploads and generated files. The `surrealdb/` subdirectory holds notebooks, notes, source records and encrypted provider credentials. Keep your Umbrel recovery information with your private backup so restored credentials can be decrypted.

[Open Notebook user guide](https://github.com/lfnovo/open-notebook/tree/v1.16.0/docs/3-USER-GUIDE) · [AI provider setup](https://github.com/lfnovo/open-notebook/blob/v1.16.0/docs/4-AI-PROVIDERS/index.md)
