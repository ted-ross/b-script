#!/usr/bin/env bash

TARGET_DIR="${1:-./library}"
total_count=1
success_count=0

echo -n "Validating the block schema ..."
if tools/validate.py resources/block-schema.yaml; then
    ((success_count++))
fi

echo "Validating all blocks in the library"
while IFS= read -r -d '' file; do
    ((total_count++))
    echo -n "    $file ..."
    if tools/validate.py resources/block-schema.yaml "$file"; then
        ((success_count++))
    fi
done < <(find "$TARGET_DIR" -type f \( -name "*.yaml" -o -name "*.yml" \) -print0)

echo "----------------------------------------"
echo "Total files processed: $total_count"
echo "Pass:                  $success_count"
echo "Fail:                  $((total_count - success_count))"

if [[ "$success_count" -eq "$total_count" ]]; then
    exit 0
else
    exit 1
fi
