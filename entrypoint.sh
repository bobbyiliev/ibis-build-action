#!/bin/bash

set -euo pipefail

# Get input values
ibis_path=${IBIS_PATH:-./}
branch=${IBIS_BRANCH:-main}
email=${EMAIL:-bobby@bobbyiliev.com}
commit_message=${COMMIT_MESSAGE:-"Updated Ibis Next Exported Files"}
skip_push=${SKIP_PUSH:-false}
# An empty formats input builds no ebook formats, for example to build only the paperback
formats=${FORMATS-"pdf,pdf-dark,epub,sample,sample-dark"}
paperback_path=${PAPERBACK_PATH:-}
workspace=$(pwd)
script_dir=$(cd "$(dirname "$0")" && pwd)

echo "🚀 Building eBooks with Ibis Next..."
echo "📁 Working directory: $(pwd)"
echo "📁 Target ibis path: ${ibis_path}"
echo "📝 Formats to build: ${formats}"
echo "🚀 Skip push: ${skip_push}"
echo "📘 Paperback path: ${paperback_path:-none}"

# Validate ibis.php exists before proceeding
if [ ! -f "${ibis_path}/ibis.php" ]; then
    echo "❌ Error: ibis.php not found at '${ibis_path}/ibis.php'"
    echo "📂 Contents of ${ibis_path}:"
    ls -la "${ibis_path}" 2>/dev/null || echo "Directory does not exist"
    echo ""
    echo "💡 Make sure:"
    echo "   1. You have run 'ibis-next init' in your ebook directory"
    echo "   2. The ibis_path input points to the correct directory"
    echo "   3. The ibis.php file exists in the specified path"
    exit 1
fi

# Add Composer global bin to PATH
export PATH="$HOME/.composer/vendor/bin:$PATH"

# Verify ibis-next is available
if ! command -v ibis-next &> /dev/null; then
    echo "❌ Error: ibis-next command not found in PATH"
    echo "🔍 Checking Composer global install..."
    composer global show hi-folks/ibis-next || echo "Package not installed"
    exit 1
fi

echo "✅ ibis-next version: $(ibis-next --version)"

# Build specified formats
echo "📖 Building eBooks in directory: ${ibis_path}"
cd "${ibis_path}"

# Ensure export directory exists
mkdir -p export

# Convert comma-separated formats to array
IFS=',' read -ra FORMAT_ARRAY <<< "${formats}"

for format in "${FORMAT_ARRAY[@]}"; do
    format=$(echo "$format" | xargs) # trim whitespace
    case "$format" in
        "pdf")
            echo "📄 Building PDF (light theme)..."
            ibis-next pdf
            ;;
        "pdf-dark")
            echo "🌙 Building PDF (dark theme)..."
            ibis-next pdf dark
            ;;
        "epub")
            echo "📱 Building EPUB..."
            ibis-next epub
            ;;
        "sample")
            echo "📑 Building sample (light theme)..."
            ibis-next sample
            ;;
        "sample-dark")
            echo "📑 Building sample (dark theme)..."
            ibis-next sample dark
            ;;
        *)
            echo "⚠️  Unknown format: $format"
            ;;
    esac
done

# Return to workspace root
cd "${workspace}"

# Paperback: a print interior PDF and a full cover for Amazon KDP
if [ -n "${paperback_path}" ]; then
    echo "📘 Building paperback in ${paperback_path}..."
    if [ ! -f "${paperback_path}/ibis.php" ] || [ ! -f "${paperback_path}/cover.json" ]; then
        echo "❌ Error: ${paperback_path} needs an ibis.php and a cover.json"
        exit 1
    fi
    paperback_dir=$(cd "${paperback_path}" && pwd)
    content_dir=$(cd "${ibis_path}/content" && pwd)
    mkdir -p "${paperback_dir}/export"
    # The paperback ibis.php sets the page size and margins, and reads the ebook's chapters
    (cd "${paperback_dir}" && ibis-next pdf light -d "${paperback_dir}" -c "${content_dir}")
    built=$(ls "${paperback_dir}"/export/*-light.pdf)
    name=$(basename "${built}" -light.pdf)
    interior="${paperback_dir}/export/${name}-paperback-interior.pdf"
    mv -f "${built}" "${interior}"
    python3 "${script_dir}/paperback/check.py" "${interior}"
    python3 "${script_dir}/paperback/cover.py" "${interior}" "${paperback_dir}/cover.json" \
        "${paperback_dir}/export/${name}-paperback-cover.pdf"
fi

# Check if we should skip git operations
if [ "${skip_push}" = "true" ]; then
    echo "ℹ️  Skipping git operations (skip_push=true)"
    echo "✅ eBooks built successfully!"
    exit 0
fi

# Check if we're in a git repository
if [ ! -d ".git" ]; then
    echo "ℹ️  Not in a git repository, skipping commit"
    echo "✅ eBooks built successfully!"
    exit 0
fi

# Check if there are changes to commit
export_dirs=("${ibis_path}/export/")
if [ -n "${paperback_path}" ]; then
    export_dirs+=("${paperback_path}/export/")
fi
if git diff --quiet HEAD -- "${export_dirs[@]}" 2>/dev/null && [ -z "$(git ls-files --others --exclude-standard -- "${export_dirs[@]}")" ]; then
    echo "ℹ️  No changes detected in export/ directory, skipping commit"
    echo "✅ eBooks built successfully!"
    exit 0
fi

# Configure Git and commit changes
echo "📝 Committing and pushing changes..."
git config --global user.email "${email}"
git config --global user.name "Ibis Build Action"

git add "${export_dirs[@]}"
git commit -m "${commit_message}"
git push origin "${branch}"

echo "✅ Successfully built and pushed eBooks to ${branch}!"
