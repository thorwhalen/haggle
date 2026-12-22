# For AI agents

`haggle` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `haggle`

Find, inspect and download Kaggle datasets from Python with the haggle package: search Kaggle, read a dataset’s description, licence, size and file list before downloading, download it once into a local cache, and read its files without unzipping. Use on “download a Kaggle dataset”, “find a dataset on Kaggle”, “is there a dataset for”, “get this kaggle.com/datasets link”, “what files are in this Kaggle dataset”, “load a Kaggle CSV into pandas”, or whenever a task needs public data that Kaggle may have.

```bash
gh skill install thorwhalen/haggle haggle --agent claude-code
```

Source: [`haggle/data/skills/haggle`](https://github.com/thorwhalen/haggle/tree/HEAD/haggle/data/skills/haggle) (bundled with the pip package).

The bundled skills are also on disk after `pip install haggle`, under the package’s `data/skills/` directory; link them into an agent without network access with `skill link-skills <that directory>`.

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/haggle/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`haggle.md`](https://thorwhalen.github.io/haggle/haggle.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/haggle/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)
