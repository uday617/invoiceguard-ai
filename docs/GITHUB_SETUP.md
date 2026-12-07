# GitHub setup

## Current state

The project is in `invoiceguard-ai/`, nested inside a different Git working tree whose `origin` is `https://github.com/uday617/IDLE`. That remote is unrelated and must not be used. I initialized a separate local Git repository in the project folder, checked and staged the relevant project files on `main`, and verified `git diff --cached --check`. No remote or commit has been created. GitHub CLI authentication was checked; it reported an invalid token, and this environment could not resolve `api.github.com`. No project-specific GitHub repository was created and nothing was pushed.

The project folder has no Git repository yet. Its `.gitignore` excludes `.env` files, local databases, uploaded invoice files, Python environments/cache, `node_modules`, build output, and editor files. Keep the existing synthetic PDFs; do not add real invoices or `.env` files.

## Create the dedicated GitHub repository after access is restored

Run PowerShell from the project folder:

```powershell
cd C:\Users\ASUS\Desktop\InvoiceGuard-AI\invoiceguard-ai
git config user.email "<your verified GitHub email>"
git status --short --ignored
git check-ignore -v backend\.env backend\data\invoiceguard.db backend\storage frontend\node_modules frontend\dist
git diff --cached --check
git status --short
git diff --cached --stat
```

Inspect the staged file list and diff before committing. Confirm that `.env`, `backend/data`, `backend/storage` contents, and any local user files are absent. Then:

```powershell
git commit -m "Prepare InvoiceGuard AI SmartDocs submission"
gh auth login -h github.com
gh auth status
gh repo view uday617/invoiceguard-ai
```

If `gh repo view` shows a repository already exists, stop and inspect its owner/content before proceeding; do not overwrite it. If it confirms no repository exists and you are signed into the intended account, create and push the dedicated public repository:

```powershell
gh repo create uday617/invoiceguard-ai --public --source . --remote origin --push
gh repo view uday617/invoiceguard-ai --web
git status --short --branch
```

Only submit the returned project repository URL after confirming its contents and visibility. The placeholder email above must be replaced with the account's verified email; no personal identity value is guessed here.
