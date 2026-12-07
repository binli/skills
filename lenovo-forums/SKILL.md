---
name: lenovo-forums
description: Read Lenovo Community threads and board listings from forums.lenovo.com links. Use for requests to summarize a discussion, analyze an error in a linked or latest reply, or find and export topics from a Lenovo forum board.
---

Run the bundled Python 3 reader with the supplied HTTPS forum URL as one quoted argument. Set `skill_dir` to the absolute **Base directory** reported when this skill loads. Run from the caller's working directory so relative output paths resolve there. The reader handles pagination and returns JSON; fetching the web page directly usually returns only the JavaScript shell.

```bash
python3 "$skill_dir/scripts/lenovo-forums.py" "$url"
```

For an export, add `-o "$output"`. For a large board, filter the JSON locally instead of putting the entire listing in the conversation.

**Threads (`/m-p/`):** Read `subject` and `posts`. Each post has `pid`, `author_name`, `create_time` (Unix seconds), and `message` (HTML or plain text). For a specific reply such as `#10194848`, match that number to `pid`. For an explicit request for the *latest* reply, select the greatest numeric `create_time`, breaking ties by numeric `pid`. The reader returns the whole thread regardless of the incoming `?page=` or fragment. If the requested post is absent, say so rather than substituting another.

Quote relevant errors as text, preserving command output and line breaks. Distinguish what the post shows from what you infer. Cite the source thread, replacing any existing fragment with `#<pid>` for the post discussed.

**Boards (`/bd-p/`):** Read `topics`. Use `subject`, `url`, `tid`, `author_name`, `create_time`, and `replies` to answer listing or filtering requests. The listing contains metadata; fetch a topic's `url` separately when the answer requires its contents.

Public links normally work anonymously. The reader can inherit `LENOVO_AUTHORIZATION` or `LENOVO_COOKIE` from the local environment if needed; don't request their values in chat. If retrieval fails, report the error rather than interpreting it as an empty result.
