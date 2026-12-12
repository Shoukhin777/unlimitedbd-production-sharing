# UnlimitedBD Production Sharing

Created and owned by Shoukhin.

Coordinate verified Windows-to-NAS production asset and render-output handoffs through operator-configured primary and backup shared-storage paths, with immutable job directories and a completion manifest.

## Quick start

Python 3.10 or newer; standard library only. Use a dedicated trusted local workspace. No installation into a live service is required.

The example prints a dry-run handoff plan. On the storage server create a dedicated workspace on the intended production dataset. Place a small UTF-8 file named .ubd-production-dataset at the root containing only the dataset_id (for the example, demo-dataset). Expose that same dataset through the two independently configured and authorized network paths; choose a primary and secondary mounted path on the producer. Do not duplicate data between separate directories and pretend they are alternate paths. Run python tool.py example.json --primary PRIMARY_ROOT --secondary BACKUP_ROOT --source SOURCE_DIR --publish to create a new job. On the consumer, run python tool.py example.json --primary PRIMARY_ROOT --secondary BACKUP_ROOT --verify. Consume files only after verification succeeds. The ready.json manifest is written last; if a transfer fails, leave the incomplete job for review and use a fresh job ID after resolving the error. Never run two producers for one job. Design example: a dedicated 40GbE storage path as primary and an independent 10GbE path as backup. Interface speed does not prove the actual file path; the operator must confirm routing and negotiated SMB sessions separately. Store actual host addresses, credentials and paths outside this repository. The same workflow supports .blend files, frames and other video/AI artifacts.

```sh
python tool.py example.json
```

## Tests

```sh
python -m unittest -v
```

## AI and automation integration

Input: A symbolic dataset identifier, unique job ID, flat list of asset filenames, operator-selected source directory, and trusted primary and secondary paths to the same shared dataset. Both paths must contain an operator-created matching dataset marker.

Output: Selected path role, streamed asset copies and verified SHA-256 completion manifest; separate consumer verification of file lengths and hashes.

Limitations: Reference application for an already mounted SMB or other shared filesystem. No mount creation, credentials, SSH/SCP, routing changes, SMB Multichannel configuration or network bandwidth claims. The path marker is an operator identity check, not authentication or proof of identical backing storage. Primary/secondary selection occurs before a write; never retries an uncertain write over the other path. Single producer per job, trusted directories and stable source files required. No cross-host distributed lock or protection from a malicious writer. Flat portable filenames only; at most 256 files, 16 GiB per file and 64 GiB total. No GPU use. Live dual-link and SMB failover have not been certified by these local tests.

Use only authorized data and systems. Do not publish local inventories, credentials or configuration. This is a scoped v0.1 community implementation, not a certification of the original private deployment.

[project-metadata.json](project-metadata.json) · [llms.txt](llms.txt)

## Search topics

#ProductionSharing #Truenas #WindowsServer #Smb #RenderFarm #Blender #Storage #FileIntegrity #Python #OpenSource #UnlimitedbdLabs #Automation

## License

MIT. See LICENSE.
