# 📚 Ibis Build Action

A fast, lightweight GitHub Action to automatically build eBooks using [Ibis Next](https://github.com/Hi-Folks/ibis-next).

![Ibis Next GitHub Action](https://user-images.githubusercontent.com/21223421/139258477-107b1da3-6c02-4a81-a827-d58380a43252.png)

## ✨ Features

- 🚀 **Super Fast**: ~30-60 seconds (no Docker!)
- 📄 **Multiple Formats**: PDF (light & dark), EPUB, samples
- 🔧 **Simple Setup**: Just add to your workflow
- 📦 **Smart Caching**: Composer dependencies cached
- 🎯 **Auto Commit**: Builds and commits export files

## 📖 About Ibis Next

[Ibis Next](https://github.com/Hi-Folks/ibis-next) is a PHP tool that lets you write eBooks in Markdown and export them to multiple formats.

## 🚀 Quick Start

### 1. Create Workflow File

Create `.github/workflows/ibis.yml`:

```yaml
name: Build eBooks

on:
  push:
    branches: [main]

permissions:
  contents: write

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4
        with:
          fetch-depth: 0
          token: ${{ secrets.GITHUB_TOKEN }}

      - name: Build eBooks with Ibis Next
        uses: bobbyiliev/ibis-build-action@main
        with:
          ibis_path: "./ebook/en"          # Path to your Ibis project
          ibis_branch: "main"              # Branch to commit to
          email: "your@email.com"          # Git commit email
          commit_message: "📚 Updated eBooks"
          php_version: "8.2"              # PHP version (optional)
          formats: "pdf,epub"              # Only build PDF and EPUB
          skip_push: "false"               # Enable git operations
```

### 2. Repository Setup

Make sure your repository has:
- An Ibis project initialized with `ibis-next init`
- The `ibis.php` configuration file
- Markdown content in the `content/` directory

## ⚙️ Inputs

| Input | Description | Required | Default |
|-------|-------------|----------|---------|
| `ibis_path` | Path to your Ibis ebook directory | No | `"./"` |
| `ibis_branch` | Branch to commit changes to | No | `"main"` |
| `email` | Email for Git commits | No | `"bobby@bobbyiliev.com"` |
| `commit_message` | Commit message for changes | No | `"Updated Ibis Next Exported Files"` |
| `php_version` | PHP version to use | No | `"8.2"` |
| `skip_push` | Skip git operations (commit/push) | No | `"false"` |
| `formats` | Formats to build (comma-separated). Empty builds none, for example with `paperback_path` only | No | `"pdf,pdf-dark,epub,sample,sample-dark"` |
| `paperback_path` | Paperback folder to build a print PDF and cover for Amazon KDP | No | `""` (skip) |

## 💡 Usage Examples

### Basic Usage (All Formats)
```yaml
- uses: bobbyiliev/ibis-build-action@main
  with:
    ibis_path: "./ebook/en"
    email: "your@email.com"
```

### PDF Only
```yaml
- uses: bobbyiliev/ibis-build-action@main
  with:
    ibis_path: "./ebook/en"
    formats: "pdf,pdf-dark"
    email: "your@email.com"
```

### Testing (No Git Operations)
```yaml
- uses: bobbyiliev/ibis-build-action@main
  with:
    ibis_path: "./ebook/en"
    skip_push: "true"
    formats: "pdf,sample"
```

### Custom Branch & Message
```yaml
- uses: bobbyiliev/ibis-build-action@main
  with:
    ibis_path: "./docs"
    ibis_branch: "gh-pages" 
    commit_message: "🤖 Auto-update documentation"
    email: "bot@company.com"
```

### Paperback for Amazon KDP
```yaml
- uses: bobbyiliev/ibis-build-action@v2.1.0
  with:
    ibis_path: "./ebook/en"
    paperback_path: "./ebook/paperback"
```

This builds two more files in `ebook/paperback/export/`, ready to upload to Amazon KDP:

- `<book>-paperback-interior.pdf`: the book without a cover page, at the print page size.
- `<book>-paperback-cover.pdf`: the full cover with back, spine and front, plus 0.125 in bleed. The spine width comes from the page count of the interior PDF (white paper by default), so it stays right when the book grows.

The paperback folder needs:

- `ibis.php`: loads the ebook's `ibis.php` and changes the page size and margins. For example, for a 6 x 9 in book:

  ```php
  <?php

  $config = require __DIR__ . '/../en/ibis.php';

  return array_merge($config, [
      'document' => [
          'format' => [152.4, 228.6],
          'margin_left' => 19.05,
          'margin_right' => 19.05,
          'margin_bottom' => 16,
          'margin_top' => 16,
      ],
      // Start a new page only at chapters
      'breakLevel' => 1,
      // No cover page: KDP takes the cover as a separate file
      'cover' => ['image' => 'none.jpg'],
  ]);
  ```

- `assets/theme-light.html`: the theme for the print PDF, usually the ebook theme with smaller fonts.
- `cover.json`: the cover settings and the back cover text:

  ```json
  {
    "front": "../cover/cover.html",
    "accent": "#6172ff",
    "front_replace": {"OPEN-SOURCE EBOOK": "OPEN-SOURCE BOOK"},
    "spine": ["Introduction to", "Docker"],
    "author": "Bobby Iliev",
    "website": "bobbyiliev.com",
    "headline": ["Package your apps", "in containers."],
    "blurb": ["First paragraph.", "Second paragraph."],
    "learn": ["Eight", "short", "topics", "for", "the", "back", "cover", "list"],
    "author_bio": "A few lines about the author."
  }
  ```

  `front` is the ebook's front cover: an HTML file with a 1654x2339 SVG, like the covers of the example projects below. `paper` can be `white` (default) or `cream`. The cover is rendered with Google Chrome, which GitHub's Ubuntu runners include.

The action warns when content falls outside the KDP margins. KDP allows spine text only from 80 pages, so shorter books get a blank spine.

## 🔄 What It Does

1. **Setup**: Installs PHP 8.2+ with required extensions (gd, zip, mbstring, intl)
2. **Install**: Downloads and caches Ibis Next via Composer
3. **Build**: Generates all formats:
   - 📄 PDF (light theme)
   - 🌙 PDF (dark theme)  
   - 📱 EPUB
   - 📑 Sample PDFs (light & dark)
4. **Paperback** (optional): Builds the print PDF and cover for Amazon KDP
5. **Commit**: Auto-commits and pushes export files if changes detected

## 🏗️ Project Structure

Your repository should look like:

```
your-ebook-repo/
├── .github/workflows/
│   └── ibis.yml
├── ebook/en/              # or your ibis_path
│   ├── ibis.php          # Ibis config file
│   ├── content/
│   │   ├── 001-intro.md
│   │   └── 002-chapter.md
│   ├── assets/
│   └── export/           # Generated files go here
└── README.md
```

## 🚀 Performance

| Build Type | Time | 
|------------|------|
| **First Run** | ~60 seconds |
| **Cached Run** | ~30 seconds |
| **Docker (old)** | ~2-3 minutes |

## 📚 Example Projects

- [Introduction to Docker](https://github.com/bobbyiliev/introduction-to-docker-ebook)
- [Introduction to Git and GitHub](https://github.com/bobbyiliev/introduction-to-git-and-github-ebook)
- [Introduction to Bash Scripting](https://github.com/bobbyiliev/introduction-to-bash-scripting)
- [Introduction to SQL](https://github.com/bobbyiliev/introduction-to-sql)
- [Laravel tips and tricks](https://github.com/bobbyiliev/laravel-tips-and-tricks-ebook)

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

MIT License - see [LICENSE.md](LICENSE.md) for details.
