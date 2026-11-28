# vendor/: upstream skills

Third-party skill repos, pulled in as **git submodules** (pinned pointers to the
originals, not copies). Nothing in here is edited.

| File | Purpose |
|---|---|
| `sources.json` | The list of original sources: repo, URL, license, group, notes, pinned commit, enabled skills |
| `manifest.txt` | Which upstream skills `scripts/install.sh` links. Comment a line out to drop one |

```bash
python3 scripts/vendor.py status          # what's pinned
python3 scripts/vendor.py update          # pull every upstream, report changed/new/removed skills
python3 scripts/vendor.py add owner/repo --group "Design & UI"
```

Or just ask an agent to "update my skills": the `update-dotagents` skill knows the procedure.
