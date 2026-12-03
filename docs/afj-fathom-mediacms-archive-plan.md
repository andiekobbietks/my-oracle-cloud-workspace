# AFJ Cardiff Fathom-to-MediaCMS Archive Plan

**Status:** Design / pre-deployment only  
**Owner:** AFJ Cardiff archive project  
**Infrastructure home:** `my-oracle-cloud-workspace`  
**Last reviewed:** 2026-12-03

This runbook records the proposed archive architecture for AFJ Cardiff Fathom meeting recordings, hosted on an OCI virtual machine managed through Elestio BYOVM and served through MediaCMS. It is a planning document, not an authorisation to create, modify, or pay for cloud resources.

## 1. Goals and non-goals

### Goals

- Preserve AFJ Cardiff meeting recordings in their original downloadable MP4 quality.
- Transfer recordings directly from Fathom to the OCI VM, without routing the video through a personal computer.
- Make recordings discoverable in a private MediaCMS library, with useful meeting metadata and companion transcripts/summaries/action items.
- Prevent duplicate imports and verify every stored original with SHA-256.
- Keep the initial deployment within Elestio's published free BYOVM resource ceiling, if compatibility and OCI billing checks pass.
- Use LXD snapshots for local rollback where the installed platform supports them, while being explicit that snapshots are not an independent backup.

### Non-goals

- No second VM, LXD cluster, high-availability design, or paid object-storage dependency in the initial plan.
- No automatic deletion of Fathom source recordings.
- No assumption that transcoding every video is necessary.
- No assumption that an OCI PAYG account or an Always Free eligible shape guarantees a £0 invoice.
- No provisioning, firewall changes, disk formatting, kernel changes, or Elestio onboarding as part of this document.

## 2. Proposed architecture

```text
Fathom account / API
        |
        | list meetings, request recording download,
        | retrieve transcript, summary and action items
        v
OCI VM (Oracle Linux; compatibility not yet confirmed)
  - Elestio BYOVM management agent (only after OS/architecture approval)
  - AFJ ingestion worker
  - temporary staging area
  - MediaCMS + its required database, queue and media services
        |
        +--> private AFJ Cardiff MediaCMS library
        |
        +--> import manifest (IDs, hashes, sizes, status)
        |
        +--> LXD snapshots for local rollback (if supported/configured)
```

The ingestion worker and MediaCMS may run on the same VM to stay within the small initial footprint. Keep the ingestion worker logically separate from MediaCMS so that failed imports can be retried without changing the media platform.

## 3. VM and Elestio constraints

Elestio's BYOVM documentation currently states that one BYOVM service can be free when the connected VM is no larger than **2 vCPU, 4 GB RAM and 80 GB disk**. Its VM requirements list Ubuntu 20.04 or later; Ubuntu is also the recommended OS in the BYOVM guide.

The working ceiling for this design is therefore:

| Resource | Planning ceiling | Status |
|---|---:|---|
| CPU | 2 vCPU | Elestio free-tier ceiling; OCI shape mapping must be confirmed |
| RAM | 4 GB | Elestio free-tier ceiling |
| Disk | 80 GB total | Elestio free-tier ceiling; do not assume a second disk is included |
| OS | Oracle Linux | **Compatibility unconfirmed**; Elestio lists Ubuntu 20.04+ |
| Architecture | OCI Ampere A1 / ARM64 was considered | **Compatibility unconfirmed** for Elestio agent and MediaCMS dependencies |

**Blocking compatibility gate:** before creating or connecting the VM, obtain confirmation from Elestio that the exact Oracle Linux release, ARM64 architecture, OCI shape and kernel are supported. The fact that Elestio accepts VMs from Oracle Cloud does not establish that every guest OS/architecture combination is supported. If Elestio requires Ubuntu, do not silently change the OS or reformat an existing boot volume; revisit the design first.

Do not treat “2 OCPU” and “2 vCPU” as interchangeable without checking the exact OCI shape's published CPU mapping and Elestio's interpretation.

## 4. £0 OCI spend gate

The required financial outcome is **£0.00 actual OCI PAYG expenditure**. This is a hard gate, not a forecast.

Elestio's free BYOVM service only removes its BYOVM management charge within the stated resource ceiling. It does not make OCI compute, boot volumes, public IPs, network egress, backups, extra storage, or other tenancy resources free.

Before any deployment, verify all of the following in the live OCI tenancy and current Oracle pricing:

1. The exact VM shape, OCPU/vCPU mapping, memory and region eligibility.
2. The boot-volume size, performance setting and applicable free allowance.
3. Public IPv4 address and network egress charges or allowances.
4. Any additional block volumes, snapshots, backup policies, load balancers, gateways or reserved IPs.
5. Current Always Free / Free Tier limits and the tenancy's existing consumption across all resources.
6. Whether the account's PAYG status changes any relevant free allowance or billing behaviour.
7. Cost Analysis and usage reports after any later, explicitly approved test.

Budgets and alerts are notification mechanisms, not hard spending caps. GitHub Actions checks and Terraform policy checks cannot guarantee that OCI will never bill the tenancy. A genuine £0 gate requires restrictive IAM/quotas and a reviewed resource plan, plus live tenancy-wide verification. If a cost-bearing dependency cannot be proven free, do not deploy it.

**Current state:** no live tenancy-wide billing, IAM, quota, resource-usage or Elestio compatibility evidence is recorded here. Therefore £0 actual spend is not yet proven.

## 5. Fathom-to-MediaCMS ingestion

Fathom's API supports listing meetings and requesting recording downloads. The current API documentation describes asynchronous recording generation: request a download, then poll its download status or use a configured destination URL. Fathom also exposes meeting content such as transcripts, summaries and action items. API keys are per user and return meetings that user can access; there is no organisation-wide API key according to Fathom's API information.

### Proposed import sequence

1. **Discover:** paginate the Fathom meetings available to the authorised AFJ account. Filter to AFJ Cardiff meetings using known meeting IDs, participants, titles, date ranges or an explicit allowlist. Do not import every accessible personal meeting by default.
2. **Request:** call Fathom's recording-download operation for each approved recording.
3. **Wait:** poll the returned download ID until the status is completed or failed, respecting Fathom's documented rate limits and retry guidance. A Fathom webhook may be used for new meeting content; validate its signature.
4. **Fetch:** download the completed MP4 directly from the VM using the returned temporary download URL. Treat signed URLs as short-lived; do not store them as durable archive references.
5. **Stage:** write to a bounded temporary directory with enough free space for the largest expected recording. Use resumable/atomic file handling where possible.
6. **Verify:** calculate SHA-256, byte size, media duration, codec and container metadata. Reject truncated files and retain the hash in the import manifest.
7. **Upload:** send the verified original to the MediaCMS upload interface/API. Confirm the exact endpoint, authentication, multipart fields and metadata schema against the deployed MediaCMS version before implementation; do not hard-code an assumed endpoint.
8. **Enrich:** attach the Fathom meeting ID, title, meeting date, participants where appropriate, source URL/reference, transcript, summary and action items. Store text companions in a searchable form as well as preserving the raw export.
9. **Confirm:** verify the MediaCMS item ID, playback, file size and hash where the platform exposes the original file for verification. Mark the manifest record complete only after successful confirmation.
10. **Clean up:** remove the staging file only after upload verification and manifest commit. Never delete the Fathom source recording as part of this workflow.

### Manifest and idempotency

Maintain one durable record per Fathom recording with at least:

- Fathom meeting ID and recording ID
- meeting title and meeting timestamp
- source account identifier (not an API secret)
- original filename, byte size, duration and SHA-256
- MediaCMS media ID and upload status
- transcript/summary/action-item retrieval status
- first-seen/imported timestamps, retry count and last error

Use the Fathom recording ID as the primary duplicate key and SHA-256 as a content-integrity check. A retry must not create a second MediaCMS entry for an already completed recording.

### Direct transfer clarification

The PC does not need to download and re-upload the video. The VM can request the Fathom download and fetch the resulting file directly, then upload it to MediaCMS. This still uses network transfer from Fathom to OCI and from the VM into MediaCMS; it only removes the PC as an intermediary. AWS CLI is not required unless an S3-compatible/object-storage step is deliberately added.

## 6. Capacity model

The Elestio ceiling is 80 GB of VM disk, not 80 GB guaranteed for videos. The OS, Elestio agent, MediaCMS, database, logs, temporary staging, thumbnails and any transcoded renditions all consume the same finite capacity unless separately provisioned.

A previous file audit surfaced one MP4 of approximately **296 MB**. Treat this as one observed example, not a representative AFJ meeting average. A provisional planning allowance of 15 GB for OS/application/database/logs/staging leaves 65 GB for media; this allowance must be replaced by measurements after a non-production install test.

| Scenario | Approx. originals at 296 MB each |
|---|---:|
| 65 GB media space, original files only | 219 |
| 65 GB with an illustrative 2× total media footprint | 109 |
| 65 GB with an illustrative 3× total media footprint | 73 |

These are arithmetic scenarios, not a promise about MediaCMS's actual storage behaviour. Actual usage depends on the original file sizes, generated renditions, thumbnails, temporary transcode files, database growth and filesystem overhead. Do not enable bulk transcoding until a representative test measures its storage and CPU impact.

Use the original Fathom MP4 as the preservation master. If a browser-compatible rendition is required, generate it selectively and retain the original. On 2 vCPU / 4 GB RAM, plan for at most one controlled FFmpeg job at a time and measure its memory, CPU and temporary-disk peaks.

### Illustrative transfer time for a 296 MB file

| Sustained link rate | Ideal transfer time |
|---:|---:|
| 5 Mbps | 7 min 54 sec |
| 10 Mbps | 3 min 57 sec |
| 25 Mbps | 1 min 35 sec |
| 50 Mbps | 47 sec |
| 100 Mbps | 24 sec |

These are payload-only theoretical estimates. Real time depends on Fathom download generation, signed-URL availability, throughput, network conditions, OCI egress path, MediaCMS upload speed and any throttling. Snapshot configuration does not make the Fathom-to-OCI transfer faster.

## 7. MediaCMS library and access model

Create a private AFJ Cardiff library with consistent metadata and role-based access. Suggested organisation:

- Meetings / planning and governance
- Workshops and class operations
- Production and creative planning
- Interviews and community stories
- Transcripts, summaries and action items

Use tags for date, meeting type, project, speakers and publication status where appropriate. Restrict access to authorised AFJ users. A recording being present in Fathom does not automatically mean it should be made visible to every MediaCMS user or published publicly.

Before import, confirm AFJ's authority to retain and redistribute each recording, participant notices/consent, applicable retention rules and access permissions. Minimise personal data in public-facing metadata. Keep API credentials in a secrets manager or protected environment variable store; never commit them to Git, logs or the manifest.

MediaCMS is the video library and playback layer. Do not assume that it provides the desired transcript full-text search experience out of the box; validate the deployed version and plan a separate text index only if needed.

## 8. Oracle Linux, LXD and snapshot strategy

Oracle Linux does not by itself guarantee that Btrfs is available. Oracle's OL9 documentation says Btrfs requires booting the Unbreakable Enterprise Kernel (UEK); the documented Btrfs features require UEK R7 or later, and the `btrfs-progs` package. Oracle Linux uses XFS by default. The actual release, architecture and running kernel must be inspected before selecting a driver.

### Read-only discovery first

Run the following on the VM and review the output before changing anything:

```bash
cat /etc/os-release
uname -r
uname -m
findmnt -no SOURCE,FSTYPE,OPTIONS /
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
df -hT
modinfo btrfs 2>&1 | head -12
modinfo zfs 2>&1 | head -12
rpm -q btrfs-progs zfs lvm2 2>&1
command -v lxc && lxc version
command -v lxc && lxc storage list
command -v lxc && lxc list
free -h
findmnt -t btrfs,zfs,xfs,ext4
```

These commands are for inspection only. Do not install packages, switch kernels, create pools, repartition disks or reformat the OCI boot volume as part of discovery.

### Storage driver decision

LXD documents local storage drivers including `dir`, `btrfs`, `lvm` and `zfs`. Btrfs, LVM and ZFS provide optimised snapshot creation; the directory backend does not provide instant snapshots and can require full copies.

Decision order for this Oracle Linux VM:

1. **Btrfs:** preferred candidate only if the running kernel is supported UEK R7+ and the actual storage layout permits a safe dedicated Btrfs pool/subvolume. Do not convert or reformat the existing boot filesystem to obtain it.
2. **LVM thin:** candidate if a suitable existing volume group/thin pool is available and the LXD/Elestio deployment supports it.
3. **ZFS:** consider only after confirming kernel/module compatibility, memory overhead, packaging and support on this exact Oracle Linux/OCI architecture.
4. **dir:** fallback if no suitable copy-on-write/block-backed option is available; account for slower, space-consuming snapshot copies.

Prefer a dedicated disk or partition for an LXD pool where possible. A loop-backed pool consumes the VM's existing disk and is not the preferred production layout. With an 80 GB total ceiling, do not allocate a pool until the OS, application, video and temporary-space budgets are measured.

### What snapshots protect

LXD snapshots on the same VM/storage pool are **local rollback points**, not independent redundancy:

- They can help recover from a bad application/configuration change or accidental deletion within the retained snapshot history.
- They do not protect against loss/deletion of the VM, boot/block volume, storage pool, tenancy or account.
- They do not provide off-site disaster recovery.
- Snapshot retention consumes space as blocks change or are deleted; the actual overhead is workload-dependent.
- Snapshotting a container/instance does not automatically prove that a separately mounted custom video volume is included. Snapshot every relevant LXD custom volume explicitly.
- A database should be backed up consistently using its native dump/backup procedure or an application-consistent quiesce process. A crash-consistent filesystem snapshot alone is not a substitute for a verified database backup.

### Initial policy proposal (not configured)

- Daily application/configuration snapshot, retain 7.
- Daily database-native backup, retain 7 locally only as a short-term convenience.
- Daily video-volume snapshot, retain 7 only if measured free space supports it.
- Before upgrades or migrations, take a named pre-change snapshot and verify restore steps.
- Monitor pool usage and alert before snapshot growth threatens upload/transcode headroom.
- Test restoration to a disposable target before relying on snapshots.

A separate off-VM backup would be required for genuine disaster recovery. Because the project has a hard £0 OCI constraint, do not add paid backup or object storage without explicit approval and a fresh cost review.

## 9. Operational runbook and release gates

### Phase 0 — evidence gathering (read-only)

- [ ] Confirm Oracle Linux release, kernel, architecture, root filesystem and block-device layout.
- [ ] Confirm whether LXD is installed, its version, storage pool and volume layout.
- [ ] Obtain Elestio confirmation for Oracle Linux + ARM64 + exact OCI shape.
- [ ] Verify OCI shape CPU mapping and all current free allowances in the live tenancy.
- [ ] Review tenancy-wide usage, quotas, IAM permissions, budgets and cost analysis.
- [ ] Confirm Fathom API key access to all intended AFJ recordings.
- [ ] Confirm retention, consent and access requirements with AFJ.

### Phase 1 — design validation (no production recordings)

- [ ] Validate MediaCMS deployment requirements against 2 vCPU / 4 GB RAM.
- [ ] Validate the exact MediaCMS upload API and authentication against its deployed version.
- [ ] Test one authorised, non-sensitive sample recording end-to-end.
- [ ] Measure original size, download time, upload time, CPU/RAM, transcode peak and final disk use.
- [ ] Validate transcript/summary attachment and private access controls.
- [ ] Test idempotent retry, interrupted download, interrupted upload and checksum failure.
- [ ] Test LXD snapshot and restore on disposable data.

### Phase 2 — production import (requires separate explicit approval)

- [ ] Confirm the £0.00 OCI spend gate with current tenancy evidence.
- [ ] Confirm Elestio OS/architecture support.
- [ ] Confirm backup and recovery limitations are accepted.
- [ ] Approve the AFJ recording allowlist and import window.
- [ ] Import in small batches with capacity checks after each batch.
- [ ] Reconcile the manifest against MediaCMS and Fathom after each batch.

**Stop conditions:** any unverified OCI charge, unsupported Elestio OS/architecture, insufficient disk headroom, missing recording permission, checksum mismatch, unbounded transcode queue, or failed restore test.

## 10. Known unknowns

The following are deliberately unresolved and must not be presented as completed facts:

- Exact Oracle Linux major/minor release and running UEK version.
- Whether the VM is already provisioned, its exact OCI shape and current billing footprint.
- Whether Elestio accepts this Oracle Linux and ARM64 combination.
- Whether Elestio's free BYOVM service is available to this account and has not already been consumed.
- Whether the LXD host/pool exists and which storage driver is in use.
- Actual AFJ Fathom meeting count, recording-size distribution and total archive size.
- MediaCMS version, API contract, storage layout and transcoding configuration.
- Required retention period, user roles, consent and off-host backup destination.
- Live OCI charges and the ability to enforce a strict zero-spend policy.

## 11. References

- [Elestio BYOVM documentation](https://docs.elest.io/platform/cloud-providers/byovm/) — free BYOVM resource ceiling, OS and network requirements.
- [Fathom API](https://www.fathom.ai/features/api) — meeting data, recording downloads, webhooks, API key access model.
- [Fathom recording download help](https://help.fathom.video/en/articles/7974977) — MP4 download availability.
- [Oracle Linux 9: Installing the Btrfs utilities](https://docs.oracle.com/en/operating-systems/oracle-linux/9/btrfs/btrfs-InstallingtheBtrfsUtilities.html) — UEK and `btrfs-progs` requirements.
- [Oracle Linux 9: Working with a Btrfs root filesystem](https://docs.oracle.com/en/operating-systems/oracle-linux/9/btrfs/btrfs-WorkingWithaBtrfsrootFileSystem.html) — UEK R7+ requirement.
- [Oracle Linux 9: About file systems](https://docs.oracle.com/en/operating-systems/oracle-linux/9/fsadmin/fsadmin-about_file_systems.html) — XFS default and Btrfs support conditions.
- [LXD storage drivers](https://canonical.com/lxd/docs/latest/reference/storage_drivers/) — supported drivers and snapshot behaviour.
- [LXD storage pools and volumes](https://canonical.com/lxd/docs/latest/explanation/storage/) — pool/volume layout and dedicated storage considerations.
- [OCI cost and usage governance](https://docs.oracle.com/en/solutions/oci-best-practices/track-and-manage-usage-and-cost1.html) — cost analysis, budgets, quotas and controls.
