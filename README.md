# Decent Sampler ↔ Deluge Converter

A Python application for bidirectional conversion between Decent Sampler (.dspreset/.dslibrary) and Synthstrom Deluge multisample instrument formats.

## Features

- ✅ Convert Decent Sampler presets to Deluge multisamples
- ✅ Convert Deluge multisamples to Decent Sampler format
- ✅ Support for .dslibrary files (multiple presets)
- ✅ Preserves pitch mappings and sample zones
- ✅ Handles tuning/cents adjustments
- ✅ Automatic MIDI note range calculation

## Installation

### Requirements
- Python 3.7 or higher
- No external dependencies (uses standard library only)

### Setup
```bash
# Make the script executable (Linux/Mac)
chmod +x ds_deluge_converter.py

# Or run with python
python ds_deluge_converter.py --help
```

## Usage

### Convert Decent Sampler → Deluge

```bash
python ds_deluge_converter.py ds2deluge <input.dspreset> [options]
```

**Options:**
- `-o, --output DIR` - Output directory (default: ./deluge_output)
- `-s, --samples-dir PATH` - Base path for samples in Deluge (default: SAMPLES/Multisamples)

**Examples:**

```bash
# Convert a single preset
python ds_deluge_converter.py ds2deluge MyPiano.dspreset -o ./deluge_synths

# Convert a library with multiple presets
python ds_deluge_converter.py ds2deluge MyLibrary.dslibrary -o ./deluge_synths

# Specify custom sample base path
python ds_deluge_converter.py ds2deluge Piano.dspreset -o ./output -s SAMPLES/Custom
```

**What happens:**
1. Reads the Decent Sampler XML structure
2. Extracts sample mappings, root notes, and ranges
3. Converts to Deluge's sampleRanges format
4. Creates XML files in Deluge format
5. If input is .dslibrary, creates separate XML files for each preset

**Output structure:**
```
deluge_output/
├── MyPiano.XML           # Deluge synth preset
└── MyStrings.XML         # Another preset (if from .dslibrary)
```

### Convert Deluge → Decent Sampler

```bash
python ds_deluge_converter.py deluge2ds <input.XML> [options]
```

**Options:**
- `-o, --output DIR` - Output directory (default: ./ds_output)
- `-s, --samples-dir DIR` - Directory containing samples (optional)

**Examples:**

```bash
# Convert a Deluge preset
python ds_deluge_converter.py deluge2ds SYNTH001.XML -o ./ds_presets

# With samples directory specified
python ds_deluge_converter.py deluge2ds SYNTH001.XML -o ./ds_presets -s ./samples
```

**Output structure:**
```
ds_output/
└── SYNTH001.dspreset     # Decent Sampler preset
```

## Understanding the Formats

### Decent Sampler Format (.dspreset)

Decent Sampler uses XML to define:
- **Groups**: Collections of samples (can be for round-robins, velocity layers, etc.)
- **Samples**: Individual audio files with:
  - `path`: File location
  - `rootNote`: The "natural" pitch of the sample (MIDI note number)
  - `loNote`/`hiNote`: MIDI note range this sample covers
  - `loVel`/`hiVel`: Velocity range
  - `tuning`: Fine-tuning in cents

**Example:**
```xml
<DecentSampler minVersion="1.0.0">
  <groups>
    <group name="Main">
      <sample path="./samples/C3.wav" rootNote="60" loNote="57" hiNote="62"/>
      <sample path="./samples/C4.wav" rootNote="72" loNote="69" hiNote="74"/>
    </group>
  </groups>
</DecentSampler>
```

### Deluge Multisample Format (.XML)

Deluge uses XML with:
- **sampleRanges**: Defines which samples play at which notes
- **sampleRange**: Individual sample with:
  - `fileName`: Path to sample file
  - `rangeTopNote`: Highest MIDI note for this sample
  - `transpose`: Semitone offset from middle C (60)
  - `cents`: Fine-tuning adjustment

**Example:**
```xml
<sound>
  <osc1 type="sample">
    <sampleRanges>
      <sampleRange fileName="SAMPLES/Multisamples/Piano/C3.wav" 
                   rangeTopNote="62" transpose="0" cents="0">
        <zone startSamplePos="0" endSamplePos="2147483647"/>
      </sampleRange>
      <sampleRange fileName="SAMPLES/Multisamples/Piano/C4.wav" 
                   rangeTopNote="74" transpose="12" cents="0">
        <zone startSamplePos="0" endSamplePos="2147483647"/>
      </sampleRange>
    </sampleRanges>
  </osc1>
  <!-- Additional oscillator and parameter settings -->
</sound>
```

## Workflow Examples

### Example 1: Converting a Decent Sampler Library

```bash
# 1. Download a Decent Sampler library (e.g., from Pianobook)
wget https://example.com/MyPiano.dslibrary

# 2. Convert to Deluge format
python ds_deluge_converter.py ds2deluge MyPiano.dslibrary -o ./deluge_presets

# 3. Copy files to Deluge SD card
# Copy XML files to: /SYNTHS/
# Copy sample folders to: /SAMPLES/Multisamples/
```

### Example 2: Sharing Deluge Multisamples as Decent Sampler

```bash
# 1. Export from Deluge
# Copy the synth XML from your Deluge's SYNTHS folder

# 2. Convert to Decent Sampler
python ds_deluge_converter.py deluge2ds MySynth.XML -o ./ds_export

# 3. Package for distribution
# Copy your samples to the ds_export folder
# Share the .dspreset file with samples
```

## Technical Details

### MIDI Note Mapping

Both formats use MIDI note numbers (0-127):
- Middle C (C3) = 60
- A4 (440Hz) = 69

**Decent Sampler:**
- `rootNote`: The sample's natural pitch
- `loNote`/`hiNote`: Define the key range

**Deluge:**
- `transpose`: Offset from middle C (60)
  - 0 = C3 (MIDI 60)
  - 12 = C4 (MIDI 72)
  - -12 = C2 (MIDI 48)
- `rangeTopNote`: Highest key for this sample

### Conversion Logic

**DS → Deluge:**
1. Reads sample groups and individual samples
2. Calculates `transpose` as: `rootNote - 60`
3. Uses `hiNote` as `rangeTopNote`
4. Preserves tuning as `cents`

**Deluge → DS:**
1. Reads sampleRanges from oscillator 1
2. Calculates `rootNote` as: `60 + transpose`
3. Determines `loNote` from previous `rangeTopNote + 1`
4. Uses `rangeTopNote` as `hiNote`

### File Paths

The converter handles sample file paths intelligently:
- Removes Deluge's base path prefix when converting to DS
- Adds appropriate base path when converting to Deluge
- Maintains relative paths where possible

## Limitations

### Current Limitations
- Only converts sample mappings (no effects, envelopes, LFOs)
- Velocity layers require manual setup in Decent Sampler groups
- Deluge conversion focuses on OSC1 (multisamples)
- Loop points are not fully preserved
- No support for Decent Sampler round-robin sequencing

### Workarounds
- **Velocity layers**: Use multiple Decent Sampler groups, then manually configure on Deluge
- **Effects**: Apply separately in each environment
- **Complex mappings**: May require manual XML editing

## Troubleshooting

### "Sample not found" warnings
- Ensure sample files are in the correct location relative to the preset
- For .dslibrary files, samples are extracted automatically
- Check that sample file extensions match (.wav, .aif, etc.)

### Deluge shows "FILE" error
- Verify sample paths in the XML match your SD card structure
- Check that samples are in the correct folder
- Ensure proper subfolder structure under SAMPLES/Multisamples/

### Missing notes or incorrect pitch
- Verify the original preset's note mappings
- Check transpose values in the XML
- MIDI note ranges should be continuous

## Advanced Usage

### Custom Sample Paths

Edit the XML after conversion to customize sample locations:

```xml
<!-- Change from: -->
<sampleRange fileName="SAMPLES/Multisamples/MyInstrument/sample.wav" .../>

<!-- To: -->
<sampleRange fileName="SAMPLES/Custom/Path/sample.wav" .../>
```

### Batch Conversion

```bash
# Convert all .dspreset files in a directory
for file in *.dspreset; do
    python ds_deluge_converter.py ds2deluge "$file" -o ./deluge_batch
done
```

### Modifying Deluge Defaults

Edit the `default_params` in the script to change:
- Filter settings (lpfFrequency, lpfResonance)
- Envelope settings
- Volume and pan defaults

## Contributing

This converter is designed to be extensible. Key areas for enhancement:
- Loop point preservation
- Effect parameter mapping
- Velocity layer automation
- UI/GUI interface
- Additional format support (SFZ, etc.)

## Resources

- [Decent Sampler Documentation](https://decentsampler-developers-guide.readthedocs.io/)
- [Deluge Manual](https://synthstrom.com/deluge-manual/)
- [Synthstrom Forums](https://forums.synthstrom.com/)
- [Pianobook (Free Decent Sampler Libraries)](https://www.pianobook.co.uk/)

## License

This tool is provided as-is for the music production community. Feel free to modify and share.

## Changelog

### Version 1.0.0
- Initial release
- Bidirectional conversion support
- .dslibrary multi-preset support
- Basic pitch and range mapping
- Command-line interface

---

**Note**: Always keep backups of your original presets and samples before conversion!
