# MCP Server Starter

![AI apps go through one server, which checks whether a file is allowed](docs/cover.jpg)

MCP (Model Context Protocol) is a shared way for AI apps to use your tools. Write one server and every app that speaks MCP can use it.

| Before you start | |
| --- | --- |
| **Who it's for** | People who want an AI app to use their own files or tools |
| **Know first** | Simple Python, and an AI app that supports MCP |
| **Why it matters** | Without a shared way to connect, every tool has to be wired to every app separately |
| **At the end** | A small server that lets an AI app read a folder of notes safely |
| **Time and cost** | About 1 hour, free |

This one lets an AI app read a folder of notes. It is one Python file with nothing to install.

## Try it

```bash
python client.py
```

`client.py` plays the part of the AI app: it lists the tools, searches the notes, then tries to read a file it shouldn't and is refused.

## Connect it to an AI app

Most apps that support MCP have a settings file like this. Use full paths:

```json
{
  "mcpServers": {
    "notes": {
      "command": "python",
      "args": ["/full/path/to/server.py", "/full/path/to/your/notes"]
    }
  }
}
```

It shares only `.md` files in that one folder, and it can't change them.

## Make it yours

The tools are at the top of [server.py](server.py). Write a function, then add one line:

```python
tool(read_note, "Read one note.", name="File name, such as python.md"),
```

The protocol part below it can stay as it is.

## Three ideas to try

- **Easy:** Point it at a folder of your own notes.
- **Medium:** Add a tool that searches the notes by date.
- **Harder:** Connect it to something your team uses, read only, and write down exactly what it can and can't see.

## Where this is used at work

Teams use servers like this to let AI apps reach calendars, tickets and databases without opening everything.

## Next step

Read about the risks in the [Prompt Injection Lab](https://chhavi-gg.github.io/prompt-injection-lab/) before you share it, or see the whole route in [the AI path](https://github.com/chhavi-gg/agentic-ai-learning-path).

## Which version of MCP?

The [2026-07-28 version](https://modelcontextprotocol.io/specification/latest) dropped the opening handshake: every request now says which version it uses. Many tutorials still show the old way. This server accepts both.

## Good to know

- **Check every path.** Without the check in `read_note`, asking for `../../secrets` would work.
- **Print nothing extra.** Standard output is only for messages. One stray `print` breaks the connection.
- **Explain errors.** "There is no note called x. Use list_notes" helps the AI fix its own mistake.

## Check your changes

```bash
python -m unittest
```

[MIT licence](LICENSE)
