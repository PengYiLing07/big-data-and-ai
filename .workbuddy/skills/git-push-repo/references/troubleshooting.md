# 故障处理手册

先跑 `python scripts/git_flow.py check` 拿到现状，再对症下药。

## 一、认证类

| 报错关键词 | 原因 | 处置 |
|---|---|---|
| `Authentication failed` / `could not read Username` | HTTPS 用了登录密码 | 换 Personal Access Token 填入密码位 |
| `Permission denied (publickey)` | SSH 公钥没加到平台账号 | `ssh-keygen` → 上传公钥 → `ssh -T git@github.com` |
| `terminal prompts disabled` | 在非交互环境跑 push，无法输密码 | 改用令牌 + `credential.helper`，或 SSH 免密 |
| `403` / `remote: You do not have permission` | 令牌权限不足或不是该仓库成员 | 重新生成令牌并勾选 `Contents: Read and write` |
| `Repository not found` | URL 拼错，或私有仓库无权限 | `git remote -v` 核对，注意 `.git` 后缀与用户名大小写 |

## 二、推送被拒（非快进）

```
! [rejected]  main -> main (fetch first)
```

含义：远端有本地没有的提交。三种处置：

1. **推荐**：`git pull --rebase origin main` 后重推（本 skill 加 `--pull-rebase` 可自动做，冲突会 abort 并交回人工）。
2. 合并式：`git pull --no-rebase origin main` 产生一个合并提交。
3. 确认远端内容可弃（**仅限自己的分支**）：`git push --force-with-lease`。
   - 严禁对 `main` / `master` / 共享分支强推。
   - `--force-with-lease` 比 `--force` 安全：远端被别人推过就会失败而不是覆盖。

## 三、rebase 冲突

```bash
git status                 # 看 "both modified" 的文件
# 手工编辑冲突文件，删掉 <<<<<<< ======= >>>>>>> 标记
git add <冲突文件>
git rebase --continue
# 想放弃：git rebase --abort（回到 rebase 前状态）
```

## 四、提交错了文件 / 写错信息

| 情况 | 命令 | 注意 |
|---|---|---|
| 提交信息写错，**未推送** | `git commit --amend -m "新信息"` | 会改写最后一次提交 |
| 多提交了文件，**未推送** | `git reset --soft HEAD~1` 再重新 add | `--soft` 保留改动，`--mixed` 取消暂存但保留文件 |
| 已推送，想撤内容 | `git revert <sha>` | 生成反向提交，安全，适合共享分支 |
| 已推送，只想改信息 | 不建议；如必须，`git commit --amend` + `push --force-with-lease`，且先通知协作者 |

## 五、误提交了密钥 / 密码

**第一优先级是去平台把密钥作废重发**——历史里的密钥永远视为已泄露，删文件不等同于解除泄露。

```bash
# 1) 从当前版本移除并加入忽略
git rm --cached .env
echo ".env" >> .gitignore
git commit -m "chore: 移除敏感文件"
git push

# 2) 若需从全部历史抹除（会改写历史，须与协作者协调，另需备份）
#    推荐用 git-filter-repo，而不是已弃用的 filter-branch
pip install git-filter-repo
git filter-repo --path .env --invert-paths
```

## 六、大文件推不上去

- GitHub 单文件硬上限 100MB、仓库建议 <1GB；Gitee 单文件上限更小。
- 方案：
  1. 从暂存区移除并忽略：`git rm --cached big.csv` + 写进 `.gitignore`；
  2. 已进入历史：`git filter-repo --path big.csv --invert-paths`；
  3. 确实要版本管理大数据：装 Git LFS（`git lfs install` / `git lfs track "*.parquet"` / `git add .gitattributes`）。

## 七、Windows 相关

| 现象 | 处置 |
|---|---|
| 满屏 `LF will be replaced by CRLF` 警告 | 无害；`git config --global core.autocrlf true` |
| 文件权限位莫名变化 | `git config core.filemode false` |
| 中文文件名显示成 `\346\226\207` | `git config --global core.quotepath false` |
| 路径太长报 `Filename too long` | `git config --global core.longpaths true` |
| 换行符整文件 diff | 加 `.gitattributes`：`* text=auto eol=lf` |

## 八、其它

| 报错 | 处置 |
|---|---|
| `src refspec main does not match any` | 还没有任何提交：先 commit，或首次用 `git push -u origin HEAD` |
| `remote origin already exists` | 已存在则用 `git remote set-url origin <url>` |
| `fatal: not a git repository` | 目录不对，或需 `git init`（本 skill `push --init`） |
| `dubious ownership in repository` | 目录属主与当前用户不一致：`git config --global --add safe.directory <path>` |
| `error: cannot lock ref` / `index.lock` 残留 | 确认没有其它 git 进程后删除 `.git/index.lock` |

## 九、追踪引用不更新（`.git/packed-refs` 里留了陈旧条目）

**现象**：远端明明已是最新，`git status` 却长期显示 `[ahead N]`；`git fetch` 输出 `xxx..yyy  main -> origin/main`，但 `git rev-parse refs/remotes/origin/main` 的值始终不变；`git push` 成功且远端 SHA 正确。

**判定**（逐条比对三个值）：

```
git ls-remote --heads origin            # 远端真实 SHA
git rev-parse HEAD                      # 本地 HEAD
git rev-parse refs/remotes/origin/main  # 本地追踪引用
grep origin/main .git/packed-refs       # 打包引用中的值
```

若「远端 SHA == 本地 HEAD ≠ 追踪引用」，说明问题只在本地记录，远端内容无误，可照常继续推送。

**处置**（把正确值写回）：

```
git update-ref refs/remotes/origin/main <远端 SHA>
git pack-refs --all     # 关键一步：让 packed-refs 采用当前值
git fetch origin        # 复核：值应保持不变，status 不再 ahead
```

**成因**：`refs/remotes/*` 一旦被 `pack-refs` 打包过，git 更新时会写入一个「松引用」`.git/refs/remotes/<remote>/<branch>`；本机曾出现松引用写入未生效、而 `packed-refs` 中的旧值持续被读取的情况，于是远端更新与本地记录脱钩。按上表手工写值再 `pack-refs --all` 可让两边重新对齐（本仓库 2026-09-17 实测有效）。

**规避**：只判断「是否需要推送」时不要依赖追踪引用，直接比对 `git rev-parse HEAD` 与 `git ls-remote --heads origin`。

---

## 十、如何独立核验「文件确实到远端了」

`git ls-remote` 只能证明**分支 SHA 一致**，证明不了文件内容。要把「作业/交付物确实在远端」讲实，用远端自身的接口取证，完全不经过本地 git：

| 目的 | 通道 |
|---|---|
| 远端最新提交与时间 | `https://api.github.com/repos/<owner>/<repo>/branches/<branch>` → `commit.sha` / `commit.commit.author.date` |
| 该分支下的**完整文件清单** | `https://api.github.com/repos/<owner>/<repo>/git/trees/<branch>?recursive=1` → 遍历 `tree[].path` |
| **文件真实内容** | `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>` |

要点：

1. **清单里有名字 ≠ 文件有内容**。曾遇到远端存在 `scripts/01.py` 但内容是命令行文本（跑起来 SyntaxError）、`.ipynb` 是空壳（无 `execution_count`、`outputs` 为空）。核验必须**读内容**：`.py` 看有没有 `import` / `def` / `print`；`.ipynb` 看每个 code cell 的 `execution_count` 是否有值、`outputs` 是否非空。
2. **本地 `curl` 可能被沙箱拦掉**（返回 `HTTP 000`），但 WebFetch 通道正常——用 WebFetch 拉上面的 URL，不要据此判定"仓库不存在"。
3. 公开仓库无需鉴权；私有仓库同样三条 URL 需要带 token。
4. Gitee 等平台有对应接口（`/api/v5/repos/<owner>/<repo>/git/trees/<sha>?recursive=1`），思路一致。

---

## 十一、`github.com` 整体不可达但 `api.github.com` 可达时，如何推送（2026-12-31 实测）

**现象**：`git push` 报 `ssh: connect to host github.com port 22: Connection refused`；HTTPS 报 `schannel: server closed abruptly` 或代理 `CONNECT tunnel failed, response 502`；`ssh -p 443 git@ssh.github.com` 被 `Connection reset`。同时 `curl https://api.github.com/user`（带 token）返回 200，`codeload.github.com` 也通。**结论：Git 协议端口被断，REST API 没断。**

**可用脚本**：`<工作区>/.workbuddy/tmp/api_push_commit.py`（通用版；旧的一对一脚本 `api_push.py`/`api_push_fix.py` 为首次踩坑时的临时版）。流程：本地先 `git add` + `git commit` → 脚本校验 `远端 main == 本地 HEAD~1` → 对 `HEAD~1..HEAD` 改动文件逐个 `POST /git/blobs` → `POST /git/trees`（`base_tree` = 远端父提交的 tree，**不含删除项之外的旧条目**）→ `POST /git/commits`（parent = 远端 main）→ `PATCH /git/refs/heads/main`（`force:false`，fast-forward 即可）→ 最后让本地 `refs/heads/main`、`refs/remotes/origin/main` 指向 API 生成的同一个 SHA。

**四个必须知道的坑**：

1. **blob 必须取 git 对象内容，不能读工作区文件**。Windows `core.autocrlf=true` 下工作区是 CRLF、对象库是 LF，直接 `open(path,'rb').read()` 会导致远端 tree 与本地 tree 的 SHA 不同（全部文本文件 diff 变全行改动）。正确做法：`git cat-file blob HEAD:<path>` 取字节。
2. **API 生成的 commit SHA 与本地不同**：GitHub 会把 commit message 的尾换行去掉、作者时区按传入的 `date` 保留（传 `%aI` 这种 `+08:00` 形式，存储为 `+0800`）。想让本地与远端**完全同 SHA**：用 `git hash-object -t commit -w --stdin` 按「tree/parent/author/committer（epoch +0800）/空行/message 不带尾换行」重建对象，再 `update-ref refs/heads/main <sha>`。脚本里已封装并断言 `== API 返回值`。
3. **推完后 `git status` 报 `ahead N`**：又是第九节的 packed-refs 陈旧条目问题，按第九节处置（`update-ref` 后 `pack-refs --all`；若无效则手工 `mkdir -p .git/refs/remotes/origin && printf "<sha>\n" > .git/refs/remotes/origin/main && git pack-refs --all`）。**2026-12-31 实测更狠的一条**：`git update-ref refs/remotes/origin/main <sha>`（甚至 `git -C <repo>` 形式）会**静默成功但值不变**，命令返回 0、无报错，`rev-parse` 读回还是旧值——所以别信返回码，改完必须 `git rev-parse refs/remotes/origin/main` 读回核对；最稳的是直接用 Python 写松散引用文件 `.git/refs/remotes/origin/main`（内容 `<sha>\n`）再 `git pack-refs --all`。已封装成 `<工作区>/.workbuddy/tmp/sync_refs_api.py`（从 API 取远端 main → 穷举「message 尾换行 × author/committer 时区」重建同 SHA 对象 → 写 heads/main 与 remotes/origin/main 松散引用 → pack-refs → 打印 status 首行），API 推完跑一次即可，无需再手搓。
4. **`PATCH /git/refs/heads/main` 的 `force`**：fast-forward（父提交就是远端当前 tip）必须传 `force:false`；只有纠正自己刚推错且确认远端 tip 仍是自己那次提交时才可用 `force:true`，并在汇报里向用户说明。

**核对**：`GET /repos/<owner>/<repo>/commits/main` 看 `sha` 与 `files[]`；`GET /contents/<path>?ref=main` 确认新目录/文件真到了远端。

---

## 十二、用 API 合并 PR 后：merge commit 带 gpgsig，普通重建会失败（2026-12-31 实测 PR #4）

**现象**：`PUT /pulls/<n>/merge` 合并后，`sync_refs_api.py` 穷举「message 尾换行 × author/committer 时区」重建 merge commit 全部 MISMATCH。原因：GitHub 代建的 merge commit 带 **GPG 签名（gpgsig 头）**，committer 是 `GitHub <noreply@github.com>`，不重建出 gpgsig 就永远对不上 SHA。

**正确做法**（不必穷举）：
1. `GET /repos/<owner>/<repo>/commits/<merge_sha>`，取 `commit.verification.payload`（被签名的提交原文：tree/parent/author/committer/空行/message）与 `commit.verification.signature`（armored PGP 签名）。
2. 按 git commit 对象的 gpgsig 头格式插回去：把签名作 `"gpgsig " + sig.replace("\n", "\n ")`（换行后每行含空行都要加一个空格前缀），插在 committer 行之后、`\n\n` 与 message 之前：
   ```python
   head, body = payload.split("\n\n", 1)
   raw = head + "\n" + "gpgsig " + sig.replace("\n", "\n ") + "\n\n" + body
   ```
3. `git hash-object -t commit -w --stdin` 喂 `raw`，返回 SHA 应等于 merge commit SHA（PR #4 实测 `85e2656…` 命中）。
4. PR 分支 commit 本身（无签名）仍用第十一节第 2 条的穷举法重建；只有 merge commit 需要本体。

**同一天踩的第二个坑**：`git checkout -b <newbranch>` 报 `No commits yet`／把全部文件变成 `new file` 的 root-commit 场景——根因还是第十一节第 3 条「`update-ref` 静默不写引用」：新分支引用没写盘，HEAD 被改成该分支名后变成 orphan。**别在这种状态下 `git commit`**（会造出 175 个文件的 root commit）。恢复：先手工写回引用文件（`.git/refs/heads/main`、`.git/refs/remotes/origin/main` 等）→ `git pack-refs --all` → 需要新分支时用 `git commit-tree <tree> -p <parent> -m <msg>` 再用 Python 写 `.git/refs/heads/<branch>` 与 `.git/HEAD`，最后 `pack-refs`。

