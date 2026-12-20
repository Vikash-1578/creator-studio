# WhisperX + torchcodec + PyTorch with ffmpeg on Windows 11 (RTX 5050 / sm_120)

**Scope note on evidence.** Two classes of evidence appear below and are labelled:
- **[VERIFIED-LOCAL]** — I ran the command or read the file in this project's own `.venv`
  (`C:\Users\ASUS\Desktop\New folder\creator-studio\.venv`) on 2026-12-20. This is primary
  evidence about *this exact stack*.
- **[SOURCE]** — upstream documentation, source code or issue threads, with URL.

**Headline finding, stated up front because it changes the question:** the workaround is not
merely fragile — **it is already gone, and nothing has broken.** `zz_creator_studio_ffmpeg7.pth`
is no longer present in site-packages, `import torchcodec` currently fails, and WhisperX,
torchaudio, librosa, soundfile and `whisperx.diarize.DiarizationPipeline` all still import and
load audio correctly. WhisperX 3.8.6 does not use torchcodec for anything on this stack.

---

## Which ffmpeg major versions does torchcodec 0.7 support on Windows, and how does it locate the shared libraries at import time?

### Takeaway
torchcodec 0.7.0 supports **FFmpeg 4, 5, 6 and 7 only** (not 8, not 9), and it locates ffmpeg
purely through the **operating system's own DLL resolution** for the dependencies of its own
prebuilt `libtorchcodec_core{4,5,6,7}.dll` — it never looks at `PATH`, never reads an env var,
and has no configuration hook of any kind.

### Cited Findings
- torchcodec 0.7.0's loader iterates `for ffmpeg_major_version in (7, 6, 5, 4)`, trying
  `torch.ops.load_library()` on `libtorchcodec_core{N}.dll`, then `libtorchcodec_custom_ops{N}.dll`,
  then importing `libtorchcodec_pybind_ops{N}.pyd`, and stops at the first version where *all three*
  load. Its failure message says "We support versions 4, 5, 6 and 7." — **[VERIFIED-LOCAL]**
  `.venv\Lib\site-packages\torchcodec\_core\ops.py`, function `load_torchcodec_shared_libraries()`
  (lines 25–82).
- The wheel ships eight prebuilt binaries, one set per ffmpeg major: `libtorchcodec_core4/5/6/7.dll`,
  `libtorchcodec_custom_ops4/5/6/7.dll`, `libtorchcodec_pybind_ops4/5/6/7.pyd` —
  **[VERIFIED-LOCAL]** `ls .venv\Lib\site-packages\torchcodec\`.
- The v0.7.0 README states: "TorchCodec supports all major FFmpeg versions in [4, 7]" and the only
  install command it offers for ffmpeg is `conda install "ffmpeg<8"` —
  [torchcodec v0.7.0 README](https://raw.githubusercontent.com/pytorch/torchcodec/v0.7.0/README.md).
- `libtorchcodec_core7.dll`'s import table references exactly these ffmpeg DLLs, by **plain,
  unmangled SONAME**: `avcodec-61.dll`, `avformat-61.dll`, `avutil-59.dll`, `avfilter-10.dll`,
  `swscale-8.dll`, `swresample-5.dll` — plus `c10.dll` and `torch_cpu.dll` (from `torch\lib`),
  `MSVCP140.dll`, `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll` and the UCRT `api-ms-win-crt-*` stubs.
  **It does NOT reference `avdevice-61.dll` or `postproc-58.dll`.** — **[VERIFIED-LOCAL]** import-name
  scan of `.venv\Lib\site-packages\torchcodec\libtorchcodec_core7.dll`.
- There is no `torchcodec` extra, no env var and no API for pointing it at ffmpeg: the only Python-side
  path logic is `_get_extension_path()`, which resolves torchcodec's *own* bundled libraries inside the
  package directory, not ffmpeg's — **[VERIFIED-LOCAL]**
  `.venv\Lib\site-packages\torchcodec\_internally_replaced_utils.py`; corroborated by
  [the same file upstream](https://github.com/meta-pytorch/torchcodec/blob/b9e7bfe769a3ff6f55a86194de5f491c7ae67b66/src/torchcodec/_internally_replaced_utils.py).
- Current torchcodec `main` has widened support to "all major FFmpeg versions in [4, 9]" and now adds a
  Windows-specific note: "You'll need FFmpeg that comes with separate shared libraries. This is
  especially relevant for Windows users: these are usually called the 'shared' releases." That note did
  **not** exist in 0.7.0 — [torchcodec main README](https://raw.githubusercontent.com/pytorch/torchcodec/main/README.md).
- Newer torchcodec releases bake the Windows hint into the runtime error itself: 'On Windows, ensure
  you've installed the "full-shared" version which ships DLLs.' —
  [torchcodec issue #1143](https://github.com/meta-pytorch/torchcodec/issues/1143) (error text pasted by a user).

### Inferences
- Because the linkage is by plain SONAME and resolution is done by Windows itself, **any** mechanism
  that puts a directory containing `avcodec-61.dll` etc. into the extension-module DLL search path
  works identically; torchcodec has no preference and cannot be "configured". The whole problem is a
  Windows loader problem, not a torchcodec API problem.
- Exactly **six** DLLs are needed, not the eight currently vendored in `tools\ffmpeg7\`.
  `avdevice-61.dll` (7.4 MB) and `postproc-58.dll` (88 KB) are dead weight.
- The version matrix is a hard wall: ffmpeg 8 ships `avcodec-62`/`avutil-60`/`avformat-62`, which no
  torchcodec 0.7 binary links against, so an ffmpeg-8 "shared" build can never satisfy torchcodec 0.7
  however it is registered.

### Gaps
- torchcodec 0.7.0 has no release-notes page I could locate that discusses Windows DLL discovery; the
  0.7.0 README is silent on Windows entirely, which is itself the finding.

---

## Is there an officially supported pip-installable way to supply ffmpeg shared libraries to torchcodec on Windows?

### Takeaway
**No — not for this stack.** There is exactly one package that genuinely does the job
(`torchcodec-ffmpeg`), it is **third-party, not from meta-pytorch, and ships FFmpeg 8 only**, so it
cannot serve torchcodec 0.7. Every other candidate (`av`/PyAV, `imageio-ffmpeg`, `ffmpeg-python`) is
useless to torchcodec for reasons that are structural, not incidental. The only upstream-blessed
answer in 0.7.0 is **conda**.

### Cited Findings
- **`torchcodec-ffmpeg` — the only real candidate, and it does not fit.** It "bundles FFmpeg 8 (with
  NVDEC and NVENC) … inside the wheel", provides Windows x86_64 wheels, and works by calling
  `torchcodec_ffmpeg.install()` *before* torchcodec is imported: "TorchCodec then works on Linux, macOS
  and Windows, in any virtual environment, with no system-wide FFmpeg, no `PATH` editing and no conda."
  Its compatibility table starts at **TorchCodec 0.8 / torch 2.9**, and it states "torchcodec-ffmpeg
  ships FFmpeg 8.x, and will keep doing so for the foreseeable future" —
  [PyPI torchcodec-ffmpeg](https://pypi.org/project/torchcodec-ffmpeg/).
- Only **two** versions of it have ever been released — `8.1.3` and `8.1.4`, `requires_python >=3.10`.
  **No 7.x release exists.** Owner on PyPI is `tsukumijima` (Aivis Project), **not** meta-pytorch —
  [PyPI JSON API](https://pypi.org/pypi/torchcodec-ffmpeg/json).
- **`av` / PyAV cannot work, for two independent reasons.** This project already has `av` 18.1.1
  installed (as a faster-whisper dependency) and it *does* bundle ffmpeg DLLs and *does* call
  `os.add_dll_directory` on them — but (a) the DLLs are ffmpeg **8** (`avcodec-62`, `avutil-60`,
  `avformat-62`, `swresample-6`, `swscale-9`, `avfilter-11`), and (b) `delvewheel` has **name-mangled**
  every one of them, e.g. `avcodec-62-3968f151a059cd106db0fa5df83ee9c5.dll`. torchcodec links against
  the literal name `avcodec-61.dll`, so a mangled filename can never satisfy it even if the major
  version matched — **[VERIFIED-LOCAL]** `.venv\Lib\site-packages\av\__init__.py`
  (`_delvewheel_patch_1_13_2()`) and `ls .venv\Lib\site-packages\av.libs`.
- **`imageio-ffmpeg` and `ffmpeg-python` are categorically wrong tools.** `imageio-ffmpeg` ships a
  single static `ffmpeg.exe` binary and exposes it via `get_ffmpeg_exe()`; `ffmpeg-python` ships no
  binaries at all and only builds command lines for an external `ffmpeg` executable. Neither ships
  `avcodec-*.dll` and neither can be loaded into a process — [PyPI imageio-ffmpeg](https://pypi.org/project/imageio-ffmpeg/),
  [PyPI ffmpeg-python](https://pypi.org/project/ffmpeg-python/). (Not installed in this venv —
  **[VERIFIED-LOCAL]**, so no local confirmation of their contents.)
- **conda-forge is what torchcodec 0.7.0 itself recommends**: `conda install "ffmpeg<8" -c conda-forge`
  — [torchcodec v0.7.0 README](https://raw.githubusercontent.com/pytorch/torchcodec/v0.7.0/README.md).
  A torchcodec contributor repeated the conda-forge answer for Windows in a 2026 issue: "we don't ship
  Windows GPU wheels, only CPU wheels for windows. You'll need conda-forge for windows x GPU"
  (@NicolasHug) — [torchcodec issue #1289](https://github.com/meta-pytorch/torchcodec/issues/1289).
- The torchcodec-ffmpeg README's own background section documents the gap bluntly: "TorchCodec does not
  ship FFmpeg, and points to conda for it. The only installation command its installation guide gives
  for FFmpeg is `conda install ffmpeg`." It also records that "The README of TorchCodec 0.8 said that on
  Windows 'you'll need to rely on `conda` to install both pytorch and TorchCodec'", and that "Without
  conda, TorchCodec 0.8 did not find FFmpeg's DLLs even when they were on `PATH`, until users found that
  they had to call `os.add_dll_directory()` themselves" —
  [PyPI torchcodec-ffmpeg](https://pypi.org/project/torchcodec-ffmpeg/), citing
  [torchcodec#1014](https://github.com/meta-pytorch/torchcodec/issues/1014).

### Inferences
- The existence of `torchcodec-ffmpeg` is the strongest available signal that there is **no** official
  pip path: a third party built and published a wheel precisely because upstream only offers conda.
- `torchcodec-ffmpeg` *is* the correct long-term answer for this project, but only after a coordinated
  upgrade to torch ≥ 2.9 / torchcodec ≥ 0.8 — which WhisperX 3.8.6's pins forbid (see the PyTorch
  constraint section). It is worth recording as the migration target.
- Mixing conda into this project would mean conda-installing torch too (conda's own docs advise
  installing as much as possible with conda first), and PyTorch stopped publishing to its Anaconda
  channel after 2.5 — so a conda-ffmpeg + pip-torch hybrid is the fragile half-measure, not the clean one.

### Gaps
- I did not find any `pip`-installable package shipping **ffmpeg 7** shared DLLs with unmangled names
  for Windows. If one exists it is obscure enough not to surface in targeted searching.
- I could not verify whether `torchcodec_ffmpeg.install()` uses `os.add_dll_directory` specifically on
  Windows (the README says only that it makes the OS resolve the names); I did not read its source.

---

## Why does PATH not work for DLL resolution in Python 3.8+ on Windows, and what are the supported mechanisms?

### Takeaway
Since CPython 3.8 (bpo-36085), Python explicitly overrides the process-wide DLL search when loading
extension modules and `ctypes` libraries: **`PATH` and the current working directory are no longer
consulted** for load-time dependencies. The supported mechanisms are `os.add_dll_directory()`, the
system directories, and the directory containing the loading `.dll`/`.pyd` itself.

### Cited Findings
- CPython 3.8 added `os.add_dll_directory()` "on Windows for providing additional search paths for
  native dependencies when importing extension modules or loading DLLs using ctypes. (Contributed by
  Steve Dower in bpo-36085.)" — [What's New in Python 3.8](https://docs.python.org/3/whatsnew/3.8.html)
  (verbatim, confirmed by direct fetch).
- Also in 3.8, `ctypes.CDLL` gained `winmode`, and "The default flags are set to only load DLL
  dependencies from trusted locations, including the path where the DLL is stored … and paths added by
  `add_dll_directory()`. (Contributed by Steve Dower in bpo-36085.)" —
  [What's New in Python 3.8](https://docs.python.org/3/whatsnew/3.8.html) (verbatim).
- The Porting bullet in the same document states that only "the system paths, the directory containing
  the DLL or PYD file, and directories added with `add_dll_directory()`" are searched, that
  "`PATH` and the current working directory are no longer used", and advises: "If your application
  relies on these mechanisms, you should check for `add_dll_directory()` and if it exists, use it to add
  your DLLs directory while loading your library." — [What's New in Python 3.8](https://docs.python.org/3/whatsnew/3.8.html).
  ⚠️ **Caveat:** this particular bullet came back from the fetch tool as a model-extracted summary of the
  page region rather than guaranteed verbatim text. The substance is independently corroborated by the
  two verbatim `os`/`ctypes` bullets above and by the `os.add_dll_directory` entry.
- `os.add_dll_directory(path)` "Add a path to the DLL search path. This search path is used when
  resolving dependencies for imported extension modules (the module itself is resolved through
  `sys.path`), and also by `ctypes`." and **"Remove the directory by calling `close()` on the returned
  object or using it in a `with` statement."** Availability: Windows; added in 3.8 —
  [os.add_dll_directory](https://docs.python.org/3/library/os.html#os.add_dll_directory). Same caveat:
  the fetch returned this entry as a summary of the page region, not guaranteed verbatim.
- The ffmpeg CLI on `PATH` here is **ffmpeg 9.0.2** (`gyan.dev` full_build, `--enable-static`), which is
  both the wrong major version for torchcodec 0.7 *and* a static build with no `av*.dll` at all —
  **[VERIFIED-LOCAL]** `ffmpeg -version`;
  `C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg…\ffmpeg-9.0.2-full_build\bin\ffmpeg`.
  (`docs/tools-setup.md` records this as "7.1.5"; that is now stale.)
- Practical confirmation that `os.add_dll_directory` is sufficient and necessary here:
  `python -c "import os,sys,pathlib; h=os.add_dll_directory(str(pathlib.Path(sys.prefix).parent/'tools'/'ffmpeg7')); import torchcodec; print('OK', torchcodec.__version__)"` → `torchcodec OK 0.7.0`,
  whereas plain `python -c "import torchcodec"` → `RuntimeError: Could not load libtorchcodec` —
  **[VERIFIED-LOCAL]**.
- Windows users in the WhisperX tracker converged on the same mechanism independently:
  `os.add_dll_directory("D:\FFmpeg\bin")` before `import torchcodec`, "This way, no errors occur."
  (user @PureOcean, crediting a Stack Overflow commenter; **not** a maintainer) —
  [whisperX issue #1360](https://github.com/m-bain/whisperX/issues/1360).

### Inferences
- The four supported mechanisms, ranked for this project: (1) `os.add_dll_directory()` — the documented,
  intended API; (2) copying the six DLLs **next to** `libtorchcodec_core7.dll` inside
  `site-packages\torchcodec\` — works, because the loading DLL's own directory is always searched, but
  it writes into `.venv` and so has the exact same disappear-on-rebuild flaw as the `.pth`; (3) system
  directories — requires an admin-level, machine-wide install, out of scope for a project-local venv;
  (4) an application manifest — irrelevant, since the loader is `python.exe`, which the project does not own.
- Adding `tools\ffmpeg7` to `PATH` would be **pure cargo cult**: it cannot work on Python 3.8+ and will
  mislead the next person who reads the setup doc.

### Gaps
- Whether the `os.add_dll_directory` handle being garbage-collected actually removes the directory in
  practice: I tested the discard-the-handle pattern used by the `.pth` and `libtorchcodec_core7.dll`
  **still loaded** afterwards — **[VERIFIED-LOCAL]**. So the docs' `close()` wording did not bite here,
  but I cannot prove it never will. Any replacement should keep the handle alive in a module-level
  variable regardless; it costs nothing.

---

## Is `.pth` in site-packages a legitimate, supported mechanism, and what are the repository-resident alternatives?

### Takeaway
`.pth` files are a real feature of `site`, but executing code from them is **explicitly a backward-
compatibility hack and is now formally deprecated** — slated to be *silently ignored* in Python 3.18–3.19.
Building the project's correctness on it is therefore not just venv-fragile but on a deprecation
timetable. The right repository-resident alternative is an **explicit bootstrap import at the top of
every entry point**, backed by a tiny package the repo owns.

### Cited Findings
- `site` documents the execution of `.pth` lines as a legacy concession: "For backward compatibility,
  lines starting with `import` (followed by space or tab) are executed with `exec()`." —
  [site module](https://docs.python.org/3/library/site.html) (verbatim).
- The same page now carries a deprecation: "Changed in version 3.15: `.pth` file lines starting with
  `import` are deprecated." and "`import` lines in `name.pth` files are deprecated and will be
  **silently ignored in Python 3.18 and 3.19**. In Python 3.20 a warning will be produced for `import`
  lines in `name.pth` files." — [site module](https://docs.python.org/3/library/site.html) (verbatim).
- The sanctioned replacement is the new `name.start` mechanism (added in 3.15, PEP 829); "`.start` files
  are processed after all `.pth` path extensions have been applied to `sys.path`, ensuring that paths are
  available before any startup code runs", and "`import` lines in `name.pth` are silently ignored when a
  matching `name.start` file exists." — [site module](https://docs.python.org/3/library/site.html) (verbatim).
- `sitecustomize` runs *after* all path manipulation: "After these path manipulations, an attempt is made
  to import a module named `sitecustomize` …"; failures are silently swallowed: "If this import fails with
  an `ImportError` … and the exception's `name` attribute equals `'sitecustomize'`, it is silently
  ignored." `usercustomize` runs after `sitecustomize`, gated on `ENABLE_USER_SITE` —
  [site module](https://docs.python.org/3/library/site.html) (verbatim).
- **The predicted failure has already happened.** `zz_creator_studio_ffmpeg7.pth` is **not present** in
  `.venv\Lib\site-packages` — the only `.pth` there is `distutils-precedence.pth`. Consequently
  `pathlib` is absent from `sys.modules` at startup (proving no `.pth` imported it) and
  `import torchcodec` raises `RuntimeError: Could not load libtorchcodec` — **[VERIFIED-LOCAL]**
  (`find . -maxdepth 1 -iname "*.pth"`, `test -f`, and the import test).
  ⚠️ **Honest caveat:** a `cat` of that path earlier in the same session *did* print the expected
  one-liner, and minutes later the file was gone. I cannot explain the discrepancy — a concurrent
  process in this session may have created and removed it. Either way, the *current* state is: file
  absent, torchcodec broken.
- Python here is **3.11.9**, so the 3.15 deprecation does not bite today — **[VERIFIED-LOCAL]** (`python -VV`).
  WhisperX 3.8.6 allows `>=3.10,<3.14` — **[VERIFIED-LOCAL]** `whisperx-3.8.6.dist-info/METADATA`.

### Inferences
Ranking the repository-resident alternatives for this project:

1. **Explicit bootstrap module imported at the top of each entry point — best.** No `site` magic, no
   deprecation exposure, lives in git, works under `python`, `pytest`, `uvicorn` and frozen builds alike,
   and fails loudly rather than silently. Its only cost is that every entry point must remember the import,
   which a one-line lint/CI check covers.
2. **Editable-installed local package that ships its own `.pth`** — survives `pip install -e .` and is
   re-created by a documented command, but it still relies on the deprecated `import`-line behaviour and
   still writes the hook into `.venv`. It only moves the fragility, it does not remove it.
3. **`sitecustomize.py`** — must sit on `sys.path` *at interpreter start*, which in a venv means either
   dropping it into `site-packages` (same disappearing problem) or exporting `PYTHONPATH`, i.e. trading a
   venv-local file for a shell-local env var. Worse: import errors in it are **silently ignored** by
   design, which is the precise failure mode the project is trying to escape.
4. **`conftest.py`-style loader** — only runs under pytest; does nothing for the real pipeline. Not a candidate.
5. **Wrapper launcher script** (`scripts/run.ps1` setting things up before invoking python) — workable, but
   it cannot set a DLL directory for a process it has not started yet, so it would have to pass
   `-c "import bootstrap; ..."`, which is option 1 wearing a hat.
6. **A `.pth` written by hand into `.venv`** — the status quo. Worst of all: uncommitted, undiscoverable,
   silently absent, and on a deprecation clock.

### Gaps
- PEP 829 / `.start` files are Python 3.15+ only, so they are not actionable on 3.11 and I did not
  research them further.

---

## Can torchcodec be avoided entirely? What does WhisperX 3.8.6 actually use it for?

### Takeaway
**Yes, completely — and on this stack it already is.** WhisperX 3.8.6 decodes all audio with the
**ffmpeg CLI via `subprocess`**. torchcodec is pulled in only as a transitive requirement of
`pyannote.audio` 4.x, and WhisperX's diarization wrapper hands pyannote a pre-decoded waveform
dictionary, which is exactly the documented path that bypasses torchcodec. pyannote guards its
torchcodec import in `try/except` and merely warns. I verified end to end that nothing breaks.

### Cited Findings
- `whisperx/audio.py::load_audio()` shells out: `cmd = ["ffmpeg", "-nostdin", "-threads", "0", "-i",
  file, "-f", "s16le", "-ac", "1", "-acodec", "pcm_s16le", "-ar", str(sr), "-"]` run via
  `subprocess.run(...)`, with the comment "Requires the ffmpeg CLI to be installed." There is **no**
  reference to torchcodec anywhere in `whisperx/*.py` — **[VERIFIED-LOCAL]**
  `.venv\Lib\site-packages\whisperx\audio.py` lines 25–65, and `grep -rn "torchcodec" whisperx/*.py`
  (zero hits).
- Every WhisperX stage routes through that one function: `asr.py:211`, `alignment.py:135`,
  `diarize.py:132`, `transcribe.py:148` all call `load_audio(...)` — **[VERIFIED-LOCAL]**.
- `whisperx/diarize.py` feeds pyannote a waveform dict, never a path:
  ```python
  if isinstance(audio, str):
      audio = load_audio(audio)          # ffmpeg CLI
  audio_data = {'waveform': torch.from_numpy(audio[None, :]), 'sample_rate': SAMPLE_RATE}
  ```
  — **[VERIFIED-LOCAL]** `.venv\Lib\site-packages\whisperx\diarize.py` lines ~131–137.
- pyannote.audio 4.2.0 is the sole torchcodec consumer, it imports it defensively, and it documents the
  escape hatch itself. On failure it warns: "torchcodec is not installed correctly so built-in audio
  decoding will fail. Solutions are: * use audio preloaded in-memory as a `{'waveform': (channel, time)
  torch.Tensor, 'sample_rate': int}` dictionary; * fix torchcodec installation." And
  `Audio.__call__` short-circuits on `if "waveform" in file:` **before** the
  `if not TORCHCODEC_AVAILABLE: raise RuntimeError(...)` guard — **[VERIFIED-LOCAL]**
  `.venv\Lib\site-packages\pyannote\audio\core\io.py` lines 43–57 and 375–400.
- **End-to-end proof with torchcodec deliberately broken** (current real state of the venv):
  `torchaudio OK 2.8.0+cu128` / `whisperx OK` / `DiarizationPipeline import OK` / `load_audio OK` /
  `TORCHCODEC_AVAILABLE = False`, with only the pyannote `UserWarning` printed —
  **[VERIFIED-LOCAL]**.
- **And the decoders all work:** on a 2-second 16 kHz WAV generated by the PATH ffmpeg,
  `torchaudio.load` → `(1, 32000) 16000`; `soundfile.read` → `(32000,) 16000`;
  `librosa.load` → `(32000,) 16000`; `whisperx.audio.load_audio` → `(32000,) float32` —
  **[VERIFIED-LOCAL]**, all with torchcodec non-functional.
- WhisperX declares torchcodec as a hard platform-conditional dependency, so it **will be reinstalled**
  on any rebuild: `Requires-Dist: torchcodec<0.8.0,>=0.6.0; (sys_platform == "linux" and
  platform_machine == "x86_64") or sys_platform == "darwin" or sys_platform == "win32"` —
  **[VERIFIED-LOCAL]** `whisperx-3.8.6.dist-info/METADATA`.
- Community confirmation of the same conclusion: a Windows user reported simply uninstalling torchcodec
  and "It works even if it gives WhisperX warning." (user @PureOcean, not a maintainer) —
  [whisperX issue #1360](https://github.com/m-bain/whisperX/issues/1360).

### Inferences
- **What breaks if torchcodec is absent on WhisperX 3.8.6: nothing, except a warning on import.** The
  real hard dependency of this pipeline is the **ffmpeg CLI on `PATH`** — which is already satisfied by
  the winget ffmpeg 9.0.2 build, and which is version-agnostic (any modern ffmpeg CLI works, because the
  interface is `-f s16le` on stdout, not an ABI).
- Note the asymmetry worth recording in the docs: torchcodec needs ffmpeg **4–7 shared DLLs**, while
  WhisperX needs an **ffmpeg CLI of any version**. The installed ffmpeg 9 satisfies the second and can
  never satisfy the first. Two different ffmpeg requirements have been conflated in
  `docs/tools-setup.md`.
- Uninstalling torchcodec is **not** a durable fix (pip reinstalls it); making it *irrelevant* is.
  Since it is already irrelevant, the durable fix is documentation plus a guard test, not plumbing.
- Risk to flag: this holds for WhisperX **3.8.6 + pyannote 4.2.0**. A future pyannote or WhisperX could
  start calling `AudioDecoder` on a path. A pinned requirements file plus the smoke test below turns
  that from a silent breakage into a loud one.

### Gaps
- I did not execute a full transcription or a real diarization run (that needs a HF token and model
  downloads), so "nothing breaks" is proven at the import + audio-decode layer, not at the
  model-inference layer. I consider the remaining risk low, because the waveform dict is constructed
  before any pyannote call and pyannote's only torchcodec use is file reading.
- I did not check whether `faster-whisper` (which depends on `av`) ever touches torchcodec; `av` 18.1.1
  is self-contained with its own bundled ffmpeg 8, so this is almost certainly a non-issue.

---

## What do WhisperX's and torchcodec's GitHub issues recommend for Windows specifically?

### Takeaway
There is **no maintainer-endorsed Windows recipe**. The torchcodec side answers "use conda-forge"; the
WhisperX side has an open issue with community-only workarounds and no maintainer reply. The only
maintainer-adjacent statements I found are a contributor saying Windows GPU is conda-forge-only and
not a near-term priority.

### Cited Findings
- **whisperX #1360 "Could not load libtorchcodec on Windows 11" is OPEN, with no maintainer reply, no
  labels, no assignee and no linked PRs.** The reporter (@FriedGenera, Feb 24 2026) put a shared-ffmpeg
  `bin` folder on `Path`; the non-shared build gave the libtorchcodec error and the shared build gave
  "Entry Point Not Found". They also noted a version mismatch: the table "lists 0.7 for Pytorch 2.8.0 but
  0.10.0 got installed" — [whisperX issue #1360](https://github.com/m-bain/whisperX/issues/1360).
- All four workarounds in that thread come from **one non-maintainer commenter** (@PureOcean):
  (1) `os.add_dll_directory(...)` before `import torchcodec`; (2) `pip install torchcodec==0.7.0`, with
  "(The core*.dll files are causing errors in version 0.10.0)"; (3) manually copying the
  `ffmpeg-7.1.1-full_build-shared\bin\*.dll` files (GyanD/codexffmpeg) into
  `Lib\site-packages\torchcodec`; (4) uninstalling torchcodec outright —
  [whisperX issue #1360](https://github.com/m-bain/whisperX/issues/1360).
  ⚠️ That comment also asserts "Starting with Python 3.8+, reading from PATH is no longer supported" —
  correct in substance (see the CPython section) but sourced there only to an unrelated pywin32 Stack
  Overflow answer.
- **torchcodec #1289 was closed as "completed" by @NicolasHug (badge: Contributor) on 2026-03-13.** The
  only substantive replies: "we don't ship Windows GPU wheels, only CPU wheels for windows. You'll need
  conda-forge for windows x GPU" and, on Windows GPU wheels, "It's not entirely out of the picture, but
  not something we'll be able to prioritize in the coming months, sorry." The thread contains **no**
  mention of `os.add_dll_directory` or `PATH`; the `"full-shared"` advice appears only inside the pasted
  runtime-error text — [torchcodec issue #1289](https://github.com/meta-pytorch/torchcodec/issues/1289).
- A cluster of near-identical Windows reports exists, which establishes this is systemic rather than a
  local misconfiguration: [#1143](https://github.com/meta-pytorch/torchcodec/issues/1143) (torchcodec
  0.9.1 + torch 2.9.1), [#1006](https://github.com/meta-pytorch/torchcodec/issues/1006) (ComfyUI portable,
  all of core8→core4 failing), [#1147](https://github.com/meta-pytorch/torchcodec/issues/1147) ("I was
  using ffmpeg version 8, found that it might not be supported by torchcodec, so I installed version 7.1,
  still Issue persists, Nothing works"), [#998](https://github.com/meta-pytorch/torchcodec/issues/998).
- Third-party summary of the maintainer position, with the quote that characterises the situation: "most
  Windows users (even with ffmpeg installed) run into this issue unless they're using conda" — attributed
  to the author of Style-Bert-VITS2 in
  [transformers#42499](https://github.com/huggingface/transformers/issues/42499#issuecomment-3599813095),
  quoted in [PyPI torchcodec-ffmpeg](https://pypi.org/project/torchcodec-ffmpeg/).
- A Hugging Face forum answer independently gives the same shape of fix: "Keep venv + conda FFmpeg. Add
  the DLL dir correctly. Put this **at the very top** of your notebook, before any `torch` or
  `torchcodec` import." — [HF Forums](https://discuss.huggingface.co/t/cannot-load-torchcodec/169260/4).
  (Forum answer, not authoritative; included because it corroborates the ordering requirement.)

### Inferences
- Two recommendations are consistent across every source, maintainer and community alike, and both are
  load-bearing for any fix that keeps torchcodec: **(a) the ffmpeg build must be a "shared" build**
  (static builds contain no `av*.dll`), and **(b) the DLL directory must be registered before anything
  imports torchcodec** — including indirect importers such as `torchaudio`, `transformers`, `datasets`
  and `pyannote.audio`.
- The "Entry Point Not Found" dialog that #1360's reporter hit with a shared build is the signature of a
  *wrong-major* ffmpeg (DLL found, symbol absent) rather than a missing DLL — further evidence that
  version pinning matters as much as path registration.
- Given there is no maintainer recipe and the Windows story is explicitly deprioritised, betting the
  pipeline on torchcodec working on Windows is the strategic risk; removing the dependence on it is the
  strategic fix.

### Gaps
- Both GitHub pages were read through a fetch tool that may show only partial comment threads, so a later
  maintainer reply in #1360 could exist and not be reflected here.
- I did not read torchcodec #1014, the issue credited with the original `os.add_dll_directory` discovery;
  it is cited second-hand via the torchcodec-ffmpeg README.

---

## Does PyTorch 2.8.0+cu128 constrain the choice?

### Takeaway
Yes, decisively. `cu128` is mandatory for sm_120 Blackwell, torch 2.8 locks torchcodec to 0.7.x, and
0.7.x locks ffmpeg to majors 4–7. That chain is what makes every modern pip-installable ffmpeg wheel
(all of which ship ffmpeg 8+) unusable, and it cannot be broken without moving WhisperX itself.

### Cited Findings
- torchcodec's compatibility table pins one torch version per release: `0.7 ↔ torch 2.8`,
  `0.8 ↔ torch 2.9`, `0.6 ↔ torch 2.8` — [torchcodec main README](https://raw.githubusercontent.com/pytorch/torchcodec/main/README.md)
  (older-versions table) and [v0.7.0 README](https://raw.githubusercontent.com/pytorch/torchcodec/v0.7.0/README.md).
- WhisperX 3.8.6 pins both ends: `torch~=2.8.0`, `torchaudio~=2.8.0`, `torchvision~=0.23.0` and
  `torchcodec<0.8.0,>=0.6.0` — **[VERIFIED-LOCAL]** `whisperx-3.8.6.dist-info/METADATA`. So upgrading
  torchcodec to a version that `torchcodec-ffmpeg` supports requires upgrading WhisperX, torch,
  torchaudio and torchvision together.
- The installed stack is internally consistent: torch `2.8.0+cu128`, torchaudio `2.8.0+cu128`,
  torchcodec `0.7.0`, Python 3.11.9 — **[VERIFIED-LOCAL]**.
- Mismatches here are not merely noisy: the torchcodec-ffmpeg README documents that a torch/torchcodec
  mismatch "can crash the process, with a segmentation fault … or with `Windows fatal exception: code
  0xc0000139` … or an 'Entry Point Not Found' dialog on Windows", and that pyannote.audio 4.0.2/4.0.3
  required exactly `torch==2.8.0`, `torchaudio==2.8.0`, `torchcodec==0.7.0` "to avoid segmentation
  fault"; WhisperX in turn "pinned TorchCodec for torch 2.8" —
  [PyPI torchcodec-ffmpeg](https://pypi.org/project/torchcodec-ffmpeg/), citing
  [whisperX PR #1397](https://github.com/m-bain/whisperX/pull/1397) and
  [pyannote-audio#1976](https://github.com/pyannote/pyannote-audio/issues/1976).
- On torch 2.8, torchaudio does **not** route through torchcodec by default — that became the behaviour
  "since torch 2.9 (October 2025), `torchaudio.load()` and `torchaudio.save()` go through TorchCodec" —
  [PyPI torchcodec-ffmpeg](https://pypi.org/project/torchcodec-ffmpeg/). Consistent with my local test
  where `torchaudio.load` succeeded with torchcodec broken — **[VERIFIED-LOCAL]**.
- `torchcodec` 0.7.0 on Windows is **CPU-only** regardless: Windows CUDA wheels are not published, and
  the contributor's answer is conda-forge — [torchcodec main README](https://raw.githubusercontent.com/pytorch/torchcodec/main/README.md)
  ("On macOS and Windows this will install CPU-only wheels"),
  [issue #1289](https://github.com/meta-pytorch/torchcodec/issues/1289).
- torchcodec's ffmpeg and torchaudio's ffmpeg do **not** have to match: torchcodec links
  `avcodec-61`/`avutil-59` etc. by SONAME, while torchaudio 2.8 on Windows does its I/O through
  `soundfile`/`sox`-free paths and succeeded here with no ffmpeg DLL at all — **[VERIFIED-LOCAL]**.

### Inferences
- The `cu128` requirement for sm_120 is a *torch* constraint and is orthogonal to the ffmpeg problem; it
  matters only because it forces torch 2.8+, and WhisperX's `~=2.8.0` then freezes the rest of the chain.
  The RTX 5050 does **not** make the ffmpeg situation harder — torchcodec on Windows is CPU-only anyway,
  so even a working torchcodec would not use the GPU here.
- Therefore the GPU is irrelevant to this decision: the only thing the 5050 forbids is downgrading torch
  below cu128-era builds, which nobody is proposing.
- **Migration target to record:** when WhisperX publishes a release that allows torch ≥ 2.9 /
  torchcodec ≥ 0.8, switch to `pip install torchcodec-ffmpeg` + `torchcodec_ffmpeg.install()` and delete
  `tools\ffmpeg7\` entirely. Until then, that option is unavailable.

### Gaps
- I did not verify whether a newer WhisperX (3.9+/4.x) exists that relaxes `torch~=2.8.0`; that is worth
  a 2-minute check before committing to the long-term plan.

---

## Recommendation: which option to adopt, and why the others are worse

### Takeaway
**Adopt a two-part fix: (1) stop depending on torchcodec — document that WhisperX 3.8.6 decodes with the
ffmpeg CLI and that a broken torchcodec is harmless, and add a smoke test that proves it; (2) delete the
`.pth` and the vendored DLLs.** If a future dependency genuinely needs torchcodec, add a repo-owned
`bootstrap.py` imported explicitly at the top of entry points — never a `.pth`.

### Cited Findings (the four facts the recommendation rests on, all [VERIFIED-LOCAL])
- WhisperX 3.8.6 contains zero references to torchcodec and decodes via the ffmpeg CLI
  (`whisperx/audio.py`).
- `whisperx/diarize.py` passes pyannote a `{'waveform', 'sample_rate'}` dict, which pyannote handles
  before its `TORCHCODEC_AVAILABLE` guard (`pyannote/audio/core/io.py:375-400`).
- With torchcodec non-functional, `import whisperx`, `DiarizationPipeline`, `torchaudio.load`,
  `soundfile.read`, `librosa.load` and `whisperx.audio.load_audio` all succeed; only a `UserWarning` is
  emitted.
- The `.pth` is already missing and nobody noticed — which is the empirical proof that the workaround was
  load-bearing for nothing.

### The recommended change, concretely

**Step 1 — remove the workaround.**
```powershell
cd "C:\Users\ASUS\Desktop\New folder\creator-studio"
Remove-Item -Force .venv\Lib\site-packages\zz_creator_studio_ffmpeg7.pth -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force tools\ffmpeg7          # ~155 MB of vendored binaries
```

**Step 2 — pin the real dependency and prove it.** Add `scripts/check-audio-stack.py` (repo-resident,
survives any venv rebuild, runs in CI and after every `pip install`):
```python
"""Fail loudly if the audio stack cannot decode. Run after any .venv rebuild."""
import shutil, subprocess, sys, tempfile, warnings, pathlib

def main() -> int:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("FAIL: ffmpeg CLI not on PATH - WhisperX decodes audio with it.")
        return 1
    print("ok: ffmpeg CLI ->", ffmpeg)

    with tempfile.TemporaryDirectory() as td:
        wav = str(pathlib.Path(td, "tone.wav"))
        subprocess.run([ffmpeg, "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                        "-ar", "16000", "-ac", "1", "-y", wav, "-loglevel", "error"], check=True)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from whisperx.audio import load_audio
            import pyannote.audio.core.io as pio
        audio = load_audio(wav)
        assert audio.shape[0] == 16000, audio.shape
        print("ok: whisperx.load_audio ->", audio.shape, audio.dtype)
        # torchcodec is a transitive pyannote dep; WhisperX feeds pyannote a waveform
        # dict, so a non-functional torchcodec is expected and harmless here.
        print("note: pyannote TORCHCODEC_AVAILABLE =", pio.TORCHCODEC_AVAILABLE)
    return 0

if __name__ == "__main__":
    sys.exit(main())
```
Rebuild recipe becomes, in full:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch torchaudio torchvision --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
winget install Gyan.FFmpeg          # CLI only; any modern version works
.\.venv\Scripts\python.exe scripts\check-audio-stack.py
```

**Step 3 — rewrite `docs/tools-setup.md`'s "जुगाड़ 1" section** to say: WhisperX needs the **ffmpeg CLI**
(any version); torchcodec needs **ffmpeg 4–7 shared DLLs** and is unused by this pipeline; the
`UserWarning` from pyannote is expected; and the `.pth` has been removed. Also correct the stale
"ffmpeg 7.1.5" line — the machine actually has **ffmpeg 9.0.2** on `PATH` **[VERIFIED-LOCAL]**.

**Step 4 — contingency, only if something ever truly needs torchcodec.** Create `tools/bootstrap.py` in
the repo (not in `.venv`), with the handle kept alive at module scope, and import it as the *first* line
of every entry point, before `torch`/`torchaudio`/`transformers`/`pyannote`:
```python
# tools/bootstrap.py  -- committed to git; import before anything touches torch.
import os, pathlib
_HANDLES = []          # keep alive: os.add_dll_directory's handle removes the dir when closed
def install() -> None:
    d = pathlib.Path(__file__).resolve().parent / "ffmpeg7"
    if os.name == "nt" and d.is_dir():
        _HANDLES.append(os.add_dll_directory(str(d)))
    elif os.name == "nt":
        raise RuntimeError(f"ffmpeg 7 shared DLLs not found at {d}; run scripts\\fetch-ffmpeg7.ps1")
install()
```
and fetch the six required DLLs (`avcodec-61`, `avformat-61`, `avutil-59`, `avfilter-10`, `swscale-8`,
`swresample-5` — **not** `avdevice-61` or `postproc-58`, which `libtorchcodec_core7.dll` does not
reference **[VERIFIED-LOCAL]**) from a `*-full_build-shared` release in a committed
`scripts/fetch-ffmpeg7.ps1`, rather than vendoring 155 MB of binaries in git.

### Why the alternatives are worse
- **Keep the `.pth`:** invisible to git, already demonstrated to vanish, fails silently, and
  `import`-lines in `.pth` are deprecated and will be *silently ignored* in Python 3.18–3.19
  ([site module](https://docs.python.org/3/library/site.html)). Strictly dominated.
- **`pip install torchcodec-ffmpeg`:** the genuinely clean answer, but **impossible today** — it ships
  only ffmpeg 8.x and supports torchcodec ≥ 0.8 / torch ≥ 2.9, which WhisperX 3.8.6's `torch~=2.8.0`
  and `torchcodec<0.8.0` forbid ([PyPI](https://pypi.org/project/torchcodec-ffmpeg/), **[VERIFIED-LOCAL]**
  metadata). Record as the migration target.
- **conda / conda-forge ffmpeg:** what upstream recommends
  ([v0.7.0 README](https://raw.githubusercontent.com/pytorch/torchcodec/v0.7.0/README.md)), but it means
  moving the whole project off pip+venv, and mixing conda ffmpeg with pip torch is explicitly
  discouraged by conda's own docs. Enormous blast radius to fix a dependency nothing uses.
- **Put `tools\ffmpeg7` on `PATH`:** cannot work on Python 3.8+ and actively misleads
  ([What's New in 3.8](https://docs.python.org/3/whatsnew/3.8.html)).
- **Copy the DLLs into `site-packages\torchcodec\`:** technically valid (the loading DLL's own directory
  is searched) but reintroduces exactly the "lives in `.venv`, disappears on rebuild" flaw, and is the
  manual step community threads recommend ([whisperX #1360](https://github.com/m-bain/whisperX/issues/1360))
  without noticing it is the same trap.
- **`sitecustomize.py`:** swallows its own `ImportError` by design
  ([site module](https://docs.python.org/3/library/site.html)) — the silent-failure mode the project is
  trying to escape — and still needs either a `site-packages` write or a `PYTHONPATH` export.
- **`conftest.py` loader:** pytest-only; does nothing for production runs.
- **WSL / Linux:** on Linux torchcodec gets CUDA wheels and `apt`/conda ffmpeg, so it is genuinely
  easier — but it is out of scope per the Windows-only constraint, and would not help, since nothing in
  this pipeline needs torchcodec.

### Gaps
- Not validated: a full WhisperX transcription + diarization run (needs an HF token and model
  downloads). The recommendation is proven at the import and audio-decode layer; a single real run
  against a short clip would close this and is the one follow-up I would insist on before deleting
  `tools\ffmpeg7`.
- Not checked: whether a newer WhisperX release relaxes `torch~=2.8.0`, which would unlock the
  `torchcodec-ffmpeg` path immediately.
