# Working with .dslibrary Files (ZIP Archives)

## What is a .dslibrary file?

A `.dslibrary` file is **NOT an XML file** - it's a **ZIP archive** that contains:
- One or more `.dspreset` files (XML presets)
- Sample files (.wav, .aif, etc.)
- Sometimes additional resources (images, documentation)

Think of it as a complete instrument package.

## How the Converter Handles .dslibrary Files

### Automatic Detection & Processing

```bash
python3 ds_deluge_converter.py ds2deluge YourLibrary.dslibrary --copy-samples
```

**What happens behind the scenes:**

1. ✅ **Detects** it's a .dslibrary (by file extension)
2. ✅ **Extracts** the ZIP to a temporary directory
3. ✅ **Finds** all .dspreset files inside
4. ✅ **Converts** each preset to Deluge XML
5. ✅ **Copies** samples to organized folders (if --copy-samples)
6. ✅ **Cleans up** temporary extraction
7. ✅ **Reports** results for each preset

## Example: Real .dslibrary Conversion

### Input: Orchestra.dslibrary

**Contents of the ZIP:**
```
Orchestra.dslibrary (ZIP file)
├── Violin.dspreset
├── Cello.dspreset
├── Bass.dspreset
└── samples/
    ├── Violin_C3.wav
    ├── Violin_C4.wav
    ├── Cello_C2.wav
    ├── Cello_C3.wav
    ├── Bass_E1.wav
    └── Bass_E2.wav
```

### Command

```bash
python3 ds_deluge_converter.py ds2deluge Orchestra.dslibrary --copy-samples
```

### Output

```
Loading Decent Sampler preset: Orchestra.dslibrary
Found 3 presets in library

Converting: Violin
  ✓ Created: deluge_output/Violin.XML
  ✓ Sample ranges: 2
  ✓ Copied 2 sample files to: deluge_output/samples/Violin

Converting: Cello
  ✓ Created: deluge_output/Cello.XML
  ✓ Sample ranges: 2
  ✓ Copied 2 sample files to: deluge_output/samples/Cello

Converting: Bass
  ✓ Created: deluge_output/Bass.XML
  ✓ Sample ranges: 2
  ✓ Copied 2 sample files to: deluge_output/samples/Bass

Conversion complete!
```

### Result Structure

```
deluge_output/
├── Violin.XML          ← Deluge presets
├── Cello.XML
├── Bass.XML
└── samples/            ← Organized samples
    ├── Violin/
    │   ├── Violin_C3.wav
    │   └── Violin_C4.wav
    ├── Cello/
    │   ├── Cello_C2.wav
    │   └── Cello_C3.wav
    └── Bass/
        ├── Bass_E1.wav
        └── Bass_E2.wav
```

## Common .dslibrary Scenarios

### Scenario 1: Single Instrument Library

Some .dslibrary files contain just one preset:

```
Piano.dslibrary
├── Piano.dspreset
└── samples/
    ├── C2.wav
    ├── C3.wav
    ├── C4.wav
    └── C5.wav
```

**Converts to:**
```
deluge_output/
├── Piano.XML
└── samples/
    └── Piano/
        ├── C2.wav
        ├── C3.wav
        ├── C4.wav
        └── C5.wav
```

### Scenario 2: Multi-Preset Library

Larger libraries contain multiple instruments:

```
Synthwave.dslibrary
├── Bass.dspreset
├── Lead.dspreset
├── Pad.dspreset
├── Drums.dspreset
└── samples/
    └── [100+ wav files]
```

**Converts to:**
```
deluge_output/
├── Bass.XML
├── Lead.XML
├── Pad.XML
├── Drums.XML
└── samples/
    ├── Bass/
    ├── Lead/
    ├── Pad/
    └── Drums/
```

### Scenario 3: Velocity Layers

Some libraries have multiple velocity layers per instrument:

```
Piano_MultiVel.dslibrary
├── Piano_Soft.dspreset
├── Piano_Medium.dspreset
├── Piano_Hard.dspreset
└── samples/
    ├── soft/
    ├── medium/
    └── hard/
```

**Converts to 3 separate Deluge instruments:**
```
deluge_output/
├── Piano_Soft.XML
├── Piano_Medium.XML
├── Piano_Hard.XML
└── samples/
    ├── Piano_Soft/
    ├── Piano_Medium/
    └── Piano_Hard/
```

## .dslibrary vs .dspreset

| Feature | .dslibrary | .dspreset |
|---------|-----------|-----------|
| **Format** | ZIP archive | XML file |
| **Contains** | Multiple presets + samples | Single preset definition |
| **Samples included?** | Usually yes | Usually separate |
| **Distribution** | Easy (one file) | Needs samples alongside |
| **Converter handling** | Extracts automatically | Reads directly |

## Common Issues & Solutions

### Issue 1: "No .dspreset files found in library"

**Problem:** The .dslibrary doesn't contain any preset XML files

**Solution:**
- Verify it's a valid .dslibrary file
- Try opening it as a ZIP to inspect contents
- May be corrupted - re-download

### Issue 2: Sample paths don't match

**Problem:** .dspreset references samples that aren't in the ZIP

**Solution:**
- The library is incomplete
- Use `--copy-samples` to see which samples are missing
- You may need to source missing samples separately

### Issue 3: Very large library takes time

**Problem:** 500MB+ library with 100+ samples is slow

**Solution:**
- This is normal - extracting and copying takes time
- The converter shows progress for each preset
- Be patient, or convert without `--copy-samples`

## Pianobook Libraries

Many free Pianobook instruments are distributed as .dslibrary files!

**Example workflow:**

```bash
# 1. Download from Pianobook
wget https://pianobook.co.uk/library/download/MyInstrument.dslibrary

# 2. Convert with sample organization
python3 ds_deluge_converter.py ds2deluge MyInstrument.dslibrary --copy-samples

# 3. Copy to Deluge SD card
cp deluge_output/*.XML /Volumes/DELUGE/SYNTHS/
cp -r deluge_output/samples/* /Volumes/DELUGE/SAMPLES/Multisamples/

# 4. Eject SD card and play!
```

## Technical Details

### Extraction Process

```python
# What the converter does:
1. Check if file ends with .dslibrary
2. Create temp_extract directory
3. Use Python's zipfile.ZipFile() to extract
4. Search recursively for *.dspreset files
5. Convert each one
6. Clean up temp directory
```

### Sample Path Resolution

When samples are in the .dslibrary:

```
Original path in preset: "samples/C3.wav"
After extraction: "/tmp/temp_extract/samples/C3.wav"
Copied to: "deluge_output/samples/Piano/C3.wav"
XML path: "SAMPLES/Multisamples/Piano/C3.wav"
```

### Memory Usage

The converter doesn't load the entire ZIP into memory:
- Streams files during extraction
- Processes one preset at a time
- Safe for large libraries (1GB+)

## Best Practices

### ✅ DO:
- Always use `--copy-samples` with .dslibrary files
- Check the output to see how many presets were found
- Verify sample counts match expectations

### ❌ DON'T:
- Try to manually extract the .dslibrary first (converter does it)
- Worry if temp files appear during conversion (they're cleaned up)
- Expect instant results with huge libraries (be patient)

## Comparison: Manual vs Automatic

### Manual Approach (Old Way)
```bash
# 1. Unzip the library
unzip MyLibrary.dslibrary -d extracted/

# 2. Find the .dspreset files
find extracted/ -name "*.dspreset"

# 3. Convert each one individually
python3 converter.py ds2deluge extracted/Preset1.dspreset
python3 converter.py ds2deluge extracted/Preset2.dspreset
python3 converter.py ds2deluge extracted/Preset3.dspreset

# 4. Manually organize samples
mkdir -p output/samples/Preset1
cp extracted/samples/*.wav output/samples/Preset1/
# ... repeat for each preset

# Time: 15-30 minutes
```

### Automatic Approach (Current)
```bash
# One command does everything
python3 ds_deluge_converter.py ds2deluge MyLibrary.dslibrary --copy-samples

# Time: 5-10 seconds
```

## Verification

After conversion, verify your output:

```bash
# Check what was created
ls -R deluge_output/

# Count presets
ls deluge_output/*.XML | wc -l

# Count sample folders
ls deluge_output/samples/ | wc -l

# Check a specific preset
cat deluge_output/Piano.XML
```

## Summary

The converter **fully supports .dslibrary files** by:

1. ✅ **Recognizing** them as ZIP archives (not XML)
2. ✅ **Extracting** contents automatically
3. ✅ **Converting** all presets inside
4. ✅ **Organizing** samples intelligently
5. ✅ **Cleaning** up temporary files
6. ✅ **Reporting** what was created

**Just point it at the .dslibrary and add `--copy-samples` - it handles everything!**

```bash
python3 ds_deluge_converter.py ds2deluge YourLibrary.dslibrary --copy-samples
```

No manual extraction needed! 🎉
