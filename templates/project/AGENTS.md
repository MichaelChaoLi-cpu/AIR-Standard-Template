## Nayoshi project workflow

- Use the installed `initialize-project` skill for first-time setup. Read the saved
  conversation language from `etc/project-settings.json` when valid. Otherwise,
  ask in English which language the user wants to speak. Use that language in chat
  and write new project documents in English.
- Set up the folder and register its ID first. Ask about Python, Git, and DVC one
  at a time, in that order. Wait for each answer and continue to the next unanswered
  choice. The user can explicitly skip any tool. Treat setup as complete once all
  three choices are settled.
- Create the entire standard directory tree during initialization, before asking
  about optional tools. The handoff skills will write the records when used.
- Use `prepare-handoff` to write the sender's YAML and `accept-handoff` to record
  the recipient's approval. Then use `link-folders` to access approved files in
  place under `.nayoshi-links/<source-id>/` or `merge-folders` to copy them into
  the recipient project. Consult `.nayoshi-links/addresses.json` for the
  registered source folders and approved files. Follow the recipient's choice.
- Resolve bundled scripts and references relative to the installed skill. Run the
  skill against the actual project folder.

### Project folders

{{NAYOSHI_FOLDER_GUIDE}}
