# Docker findings (`feature/docker`)

## Defect 5: Exported files could not be opened outside the container
- **Request**: R7 and R8, and exchange of outputs through a mounted folder.
- **Result**: the first Docker check (`05-docker.txt`) exported both files with exit `0`, but `cat` on the host answered `Permission denied`.
- **Cause**: the correction for partial exports (`73d9921`) used `tempfile.NamedTemporaryFile`, which creates files that only their owner can read (mode `0600`). The container runs as root, so the files belonged to root and the student's user could not read them.
- **Why earlier checks missed it**: the tests and manual checks ran on Windows, where these POSIX permissions do not apply, and the tests read the files with the same user that created them.
- **Correction**: create the temporary file with a normal `open()`, which follows the system's default permissions. Written with Claude, because the Antigravity quota had run out.
- **Check**: `test_exported_files_use_normal_permissions` failed before the correction and passes after it. The student's repeated Docker check is in `08-docker-recheck.txt`.
- **Remaining limitation**: the exported files still belong to root, so the host user can read them but not edit them directly.
