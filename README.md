# PRD Analyzer — AI-Powered VSCode Extension

A VSCode extension that analyzes Product Requirements Documents in real-time, flagging missing sections, vague language, and incomplete user stories — with AI-powered suggestions via Claude.

---

## Prerequisites

- **Node.js** ≥ 18 and **npm** ≥ 9
- **Python** ≥ 3.10
- **VSCode** ≥ 1.85
- (Optional) An [Anthropic API key](https://console.anthropic.com/) for AI suggestions

---

## Setup

### 1. Clone / copy the project

Place the `prd-analyzer` folder wherever you keep projects, then open it in VSCode:

```bash
cd prd-analyzer
code .
```

### 2. Install extension dependencies

```bash
cd extension
npm install
```

### 3. Install Python backend dependencies

```bash
cd ../backend
python3 -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate         # Windows
pip install -r requirements.txt
```

### 4. Set your Anthropic API key (optional — enables AI suggestions)

Create a `.env` file in the project root:

```bash
echo 'ANTHROPIC_API_KEY=sk-ant-your-key-here' > ../.env
```

Or set it in your shell profile:

```bash
export ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

The extension also works **without** the API key — you just won't get AI-generated section templates or metric suggestions. The local analysis (vague language, structure checks, user story validation) works fully offline.

---

## Running the Extension

### Option A: Debug mode (recommended for development)

1. Open the `prd-analyzer` folder in VSCode
2. Press **F5** (or Run → Start Debugging)
3. Select **"Run Extension"** from the launch configuration
4. A new VSCode window opens with the extension loaded
5. Open `test-docs/sample-prd.md` in that window — you should see warnings appear immediately

### Option B: Compile and run manually

```bash
cd extension
npm run compile
```

Then press **F5** in VSCode to launch the Extension Development Host.

---

## What to Expect

When you open the sample PRD (`test-docs/sample-prd.md`), you'll see:

- **Yellow squiggly underlines** on vague words like "better", "faster", "somehow"
- **Warnings in the Problems panel** for missing sections (Success Metrics, Scope, Edge Cases, Risks)
- **Hints** on incomplete user stories missing the "so that [benefit]" clause
- **Info markers** on TBD/TODO placeholders
- A **status bar item** ("PRD Analyzer") you can click to trigger a full analysis

### Commands (Ctrl+Shift+P / Cmd+Shift+P)

| Command | What it does |
|---------|-------------|
| `PRD Analyzer: Analyze Current Document` | Full analysis with score |
| `PRD Analyzer: Generate Missing Section` | Pick a missing section → AI generates it |
| `PRD Analyzer: Suggest Success Metrics` | AI proposes metrics based on your PRD |

---

## Project Structure

```
prd-analyzer/
├── extension/               # VSCode extension (TypeScript)
│   ├── src/
│   │   ├── extension.ts     # Activation, listeners, local fallback analysis
│   │   ├── diagnostics.ts   # Converts issues → VSCode diagnostics
│   │   ├── commands.ts      # Command palette handlers
│   │   └── types.ts         # Shared type definitions
│   ├── package.json         # Extension manifest
│   └── webpack.config.js    # Build config
├── backend/                 # Python analysis engine
│   └── server/
│       ├── main.py          # LSP server (pygls)
│       ├── analyzer.py      # Orchestrator
│       ├── structure.py     # Section detection + template comparison
│       ├── quality.py       # Vague language, user stories, placeholders
│       ├── ai_suggestions.py # Claude API integration
│       └── templates.py     # PRD section templates + checklists
├── test-docs/
│   └── sample-prd.md        # Sample PRD with intentional flaws
└── .vscode/
    └── launch.json          # Debug configurations
```

---

## Troubleshooting

**"Python backend not available" warning:**
This is normal if you haven't installed the Python deps. The extension falls back to local analysis automatically. To enable the full backend:
```bash
cd backend && source .venv/bin/activate && pip install -r requirements.txt
```

**No diagnostics appearing:**
Make sure the file is recognized as Markdown (check the language mode in the bottom-right of VSCode). The extension only activates for `.md` files.

**Extension not loading:**
Check the Debug Console (View → Debug Console) in the Extension Development Host for errors. Most common cause is a missing `npm install`.
