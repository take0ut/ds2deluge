#!/usr/bin/env python3
"""
Decent Sampler to Deluge Converter
Converts between Decent Sampler (.dspreset) and Synthstrom Deluge multisample instrument formats
"""

import os
import sys
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import zipfile
import shutil


class DecentSamplerPreset:
    """Represents a Decent Sampler preset"""
    
    def __init__(self, filepath: Path = None):
        self.filepath = filepath
        self.name = ""
        self.min_version = "1.0.0"
        self.groups = []
        self.root = None
        
        if filepath:
            self.load(filepath)
    
    def load(self, filepath: Path):
        """Load a Decent Sampler preset file"""
        self.filepath = filepath
        self.name = filepath.stem
        
        tree = ET.parse(filepath)
        self.root = tree.getroot()
        
        # Get min version
        self.min_version = self.root.get('minVersion', '1.0.0')
        
        # Parse groups
        groups_elem = self.root.find('groups')
        if groups_elem is not None:
            for group in groups_elem.findall('group'):
                group_data = {
                    'name': group.get('name', ''),
                    'volume': float(group.get('volume', '0')),
                    'pan': float(group.get('pan', '0')),
                    'samples': []
                }
                
                for sample in group.findall('sample'):
                    sample_data = {
                        'path': sample.get('path', ''),
                        'rootNote': int(sample.get('rootNote', '60')),
                        'loNote': int(sample.get('loNote', sample.get('rootNote', '0'))),
                        'hiNote': int(sample.get('hiNote', sample.get('rootNote', '127'))),
                        'loVel': int(sample.get('loVel', '0')),
                        'hiVel': int(sample.get('hiVel', '127')),
                        'volume': float(sample.get('volume', '0')),
                        'pan': float(sample.get('pan', '0')),
                        'tuning': float(sample.get('tuning', '0')),
                        'start': int(sample.get('start', '0')),
                        'end': int(sample.get('end', '-1')),
                        'loopEnabled': sample.get('loopEnabled', 'false').lower() == 'true',
                        'loopStart': int(sample.get('loopStart', '0')),
                        'loopEnd': int(sample.get('loopEnd', '-1')),
                    }
                    group_data['samples'].append(sample_data)
                
                self.groups.append(group_data)


class DelugeMultisample:
    """Represents a Deluge multisample instrument"""
    
    def __init__(self, name: str = "SYNTH"):
        self.name = name
        self.sample_ranges = []
        self.default_params = {
            'volume': '0x50000000',
            'pan': '0x00000000',
            'lpfFrequency': '0x50000000',
            'lpfResonance': '0x80000000',
            'lpfMode': 'lpfModeLpf24',
            'hpfFrequency': '0x00000000',
            'hpfResonance': '0x80000000',
            'envelope1Attack': '0x00000000',
            'envelope1Decay': '0x80000000',
            'envelope1Sustain': '0x7FFFFFFF',
            'envelope1Release': '0x80000000',
            'portamento': '0x00000000',
        }
    
    def add_sample_range(self, filename: str, range_top_note: int, 
                        transpose: int = 0, cents: int = 0):
        """Add a sample range to the multisample"""
        self.sample_ranges.append({
            'fileName': filename,
            'rangeTopNote': range_top_note,
            'transpose': transpose,
            'cents': cents
        })
    
    def to_xml(self) -> ET.Element:
        """Convert to Deluge XML format"""
        sound = ET.Element('sound')
        
        # Add oscillators
        osc1 = ET.SubElement(sound, 'osc1')
        osc1.set('type', 'sample')
        
        # Add sample ranges
        if self.sample_ranges:
            sample_ranges = ET.SubElement(osc1, 'sampleRanges')
            
            for sr in self.sample_ranges:
                sample_range = ET.SubElement(sample_ranges, 'sampleRange')
                sample_range.set('fileName', sr['fileName'])
                sample_range.set('rangeTopNote', str(sr['rangeTopNote']))
                sample_range.set('transpose', str(sr['transpose']))
                if sr['cents'] != 0:
                    sample_range.set('cents', str(sr['cents']))
                
                # Add zone (full sample by default)
                zone = ET.SubElement(sample_range, 'zone')
                zone.set('startSamplePos', '0')
                zone.set('endSamplePos', '2147483647')  # Max int value
        
        # Add oscillator 2 (usually not used for multisamples)
        osc2 = ET.SubElement(sound, 'osc2')
        osc2.set('type', 'sample')
        osc2.set('volume', '0x80000000')
        
        # Add LFO1
        lfo1 = ET.SubElement(sound, 'lfo1')
        lfo1.set('type', 'triangle')
        lfo1.set('syncLevel', '0')
        
        # Add LFO2
        lfo2 = ET.SubElement(sound, 'lfo2')
        lfo2.set('type', 'triangle')
        
        # Add default parameters
        default_params = ET.SubElement(sound, 'defaultParams')
        for key, value in self.default_params.items():
            param = ET.SubElement(default_params, key)
            param.text = value
        
        return sound
    
    def save(self, output_path: Path):
        """Save the Deluge preset to an XML file"""
        root = self.to_xml()
        
        # Pretty print XML
        self._indent(root)
        
        tree = ET.ElementTree(root)
        tree.write(output_path, encoding='UTF-8', xml_declaration=True)
    
    @staticmethod
    def _indent(elem, level=0):
        """Add indentation to XML for pretty printing"""
        i = "\n" + level * "  "
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = i + "  "
            if not elem.tail or not elem.tail.strip():
                elem.tail = i
            for child in elem:
                DelugeMultisample._indent(child, level + 1)
            if not child.tail or not child.tail.strip():
                child.tail = i
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = i


class Converter:
    """Main converter class"""
    
    @staticmethod
    def midi_note_to_name(note: int) -> str:
        """Convert MIDI note number to note name"""
        notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        octave = (note // 12) - 1
        note_name = notes[note % 12]
        return f"{note_name}{octave}"
    
    @staticmethod
    def ds_to_deluge(ds_preset_path: Path, output_dir: Path, samples_base_dir: str = "SAMPLES/Multisamples", 
                     copy_samples: bool = False, samples_output_dir: Path = None):
        """Convert Decent Sampler preset to Deluge format
        
        Args:
            ds_preset_path: Path to .dspreset or .dslibrary file
            output_dir: Directory for XML output
            samples_base_dir: Base path for samples in Deluge XML
            copy_samples: If True, copy sample files to organized structure
            samples_output_dir: Where to copy samples (if copy_samples=True)
        """
        
        print(f"Loading Decent Sampler preset: {ds_preset_path}")
        
        # Check if it's a .dslibrary (zip file) BEFORE trying to parse as XML
        is_library = ds_preset_path.suffix.lower() == '.dslibrary'
        
        if is_library:
            # Extract the library
            temp_dir = output_dir / "temp_extract"
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            with zipfile.ZipFile(ds_preset_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            # Find all .dspreset files
            dspreset_files = list(temp_dir.rglob("*.dspreset"))
            
            if not dspreset_files:
                print("Error: No .dspreset files found in library")
                shutil.rmtree(temp_dir)
                return
            
            print(f"Found {len(dspreset_files)} presets in library")
            
            # Convert each preset
            for preset_file in dspreset_files:
                Converter._convert_single_preset(
                    preset_file, output_dir, samples_base_dir, temp_dir,
                    copy_samples, samples_output_dir
                )
            
            # Clean up
            shutil.rmtree(temp_dir)
        else:
            # Single preset file
            Converter._convert_single_preset(
                ds_preset_path, output_dir, samples_base_dir, None,
                copy_samples, samples_output_dir
            )
    
    @staticmethod
    def _convert_single_preset(preset_path: Path, output_dir: Path, 
                               samples_base_dir: str, base_extract_dir: Path = None,
                               copy_samples: bool = False, samples_output_dir: Path = None):
        """Convert a single Decent Sampler preset
        
        Args:
            preset_path: Path to .dspreset file
            output_dir: Directory for XML output
            samples_base_dir: Base path for samples in Deluge XML
            base_extract_dir: Base directory for extracted files (for .dslibrary)
            copy_samples: If True, copy sample files
            samples_output_dir: Where to copy samples
        """
        
        print(f"\nConverting: {preset_path.stem}")
        ds_preset = DecentSamplerPreset(preset_path)
        
        if not ds_preset.groups:
            print(f"  Warning: No sample groups found in {preset_path.stem}")
            return
        
        # Create output directories
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine base directory for relative sample paths
        preset_base = preset_path.parent
        
        # Create Deluge multisample
        deluge_ms = DelugeMultisample(ds_preset.name)
        
        # Collect all samples across all groups
        all_samples = []
        for group in ds_preset.groups:
            all_samples.extend(group['samples'])
        
        if not all_samples:
            print(f"  Warning: No samples found in {preset_path.stem}")
            return
        
        # Sort samples by loNote for proper mapping
        all_samples.sort(key=lambda s: s['loNote'])
        
        # Create sample folder name
        sample_folder_name = ds_preset.name.replace(' ', '_')
        
        # Setup sample output directory if copying
        if copy_samples and samples_output_dir:
            sample_dest_dir = samples_output_dir / sample_folder_name
            sample_dest_dir.mkdir(parents=True, exist_ok=True)
            copied_count = 0
            missing_count = 0
        
        # Map samples to Deluge format
        for i, sample in enumerate(all_samples):
            # Get sample path
            sample_path_str = sample['path']
            
            # Handle different path formats
            if sample_path_str.startswith('./'):
                sample_path_str = sample_path_str[2:]
            
            # Normalize path separators (convert Windows \ to Unix /)
            sample_path_str = sample_path_str.replace('\\', '/')
            
            sample_path = preset_base / sample_path_str
            
            # Check if sample exists
            if not sample_path.exists() and base_extract_dir:
                # Try relative to extraction directory
                sample_path = base_extract_dir / sample_path_str
            
            if not sample_path.exists():
                print(f"  Warning: Sample not found: {sample_path_str}")
                if copy_samples:
                    missing_count += 1
                # Continue anyway to create the XML structure
            else:
                # Copy sample if requested
                if copy_samples and samples_output_dir:
                    dest_file = sample_dest_dir / sample_path.name
                    try:
                        shutil.copy2(sample_path, dest_file)
                        copied_count += 1
                    except Exception as e:
                        print(f"  Error copying {sample_path.name}: {e}")
            
            # Create Deluge-compatible sample path
            # Format: SAMPLES/Multisamples/InstrumentName/sample.wav
            deluge_sample_path = f"{samples_base_dir}/{sample_folder_name}/{sample_path.name}"
            
            # Calculate transpose value
            # Deluge's transpose is relative to MIDI note 60 (C3)
            root_note = sample['rootNote']
            transpose = root_note - 60
            
            # Add cents if tuning is specified
            cents = int(sample['tuning'])
            
            # Use hiNote as rangeTopNote
            range_top_note = sample['hiNote']
            
            deluge_ms.add_sample_range(
                filename=deluge_sample_path,
                range_top_note=range_top_note,
                transpose=transpose,
                cents=cents
            )
        
        # Save Deluge XML
        output_xml = output_dir / f"{sample_folder_name}.XML"
        deluge_ms.save(output_xml)
        print(f"  ✓ Created: {output_xml}")
        print(f"  ✓ Sample ranges: {len(deluge_ms.sample_ranges)}")
        
        if copy_samples and samples_output_dir:
            print(f"  ✓ Copied {copied_count} sample files to: {sample_dest_dir}")
            if missing_count > 0:
                print(f"  ⚠ {missing_count} samples were missing and not copied")
        else:
            print(f"  → Place samples in: {samples_base_dir}/{sample_folder_name}/")
    
    @staticmethod
    def deluge_to_ds(deluge_xml_path: Path, output_dir: Path, samples_dir: Path = None):
        """Convert Deluge preset to Decent Sampler format"""
        
        print(f"Loading Deluge preset: {deluge_xml_path}")
        
        tree = ET.parse(deluge_xml_path)
        root = tree.getroot()
        
        # Create Decent Sampler preset
        ds_root = ET.Element('DecentSampler')
        ds_root.set('minVersion', '1.0.0')
        
        # Create groups element
        groups = ET.SubElement(ds_root, 'groups')
        group = ET.SubElement(groups, 'group')
        group.set('name', 'Default')
        
        # Find sample ranges
        osc1 = root.find('.//osc1')
        if osc1 is None:
            print("Error: No oscillator 1 found in Deluge preset")
            return
        
        sample_ranges = osc1.find('sampleRanges')
        if sample_ranges is None:
            print("Error: No sample ranges found in Deluge preset")
            return
        
        # Convert each sample range
        prev_top_note = -1
        for sr in sample_ranges.findall('sampleRange'):
            file_name = sr.get('fileName', '')
            range_top_note = int(sr.get('rangeTopNote', '127'))
            transpose = int(sr.get('transpose', '0'))
            cents = int(sr.get('cents', '0'))
            
            # Calculate root note (Deluge transpose is relative to C3/MIDI 60)
            root_note = 60 + transpose
            
            # Calculate loNote (previous rangeTopNote + 1)
            lo_note = prev_top_note + 1 if prev_top_note >= 0 else 0
            hi_note = range_top_note
            
            # Create Decent Sampler sample element
            sample = ET.SubElement(group, 'sample')
            
            # Convert file path
            # Remove SAMPLES/Multisamples/ prefix if present
            sample_path = file_name
            if samples_dir:
                # Make path relative
                sample_path = f"./{Path(file_name).name}"
            
            sample.set('path', sample_path)
            sample.set('rootNote', str(root_note))
            sample.set('loNote', str(lo_note))
            sample.set('hiNote', str(hi_note))
            sample.set('loVel', '0')
            sample.set('hiVel', '127')
            
            if cents != 0:
                sample.set('tuning', str(cents))
            
            prev_top_note = range_top_note
        
        # Save Decent Sampler preset
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{deluge_xml_path.stem}.dspreset"
        
        # Pretty print
        Converter._indent_ds(ds_root)
        
        tree = ET.ElementTree(ds_root)
        tree.write(output_file, encoding='UTF-8', xml_declaration=True)
        
        print(f"✓ Created: {output_file}")
        print(f"✓ Samples: {len(sample_ranges.findall('sampleRange'))}")
    
    @staticmethod
    def _indent_ds(elem, level=0):
        """Indent XML elements for pretty printing"""
        i = "\n" + level * "  "
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = i + "  "
            if not elem.tail or not elem.tail.strip():
                elem.tail = i
            for child in elem:
                Converter._indent_ds(child, level + 1)
            if not child.tail or not child.tail.strip():
                child.tail = i
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = i


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Convert between Decent Sampler and Deluge multisample formats'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Conversion direction')
    
    # DS to Deluge
    ds2deluge = subparsers.add_parser('ds2deluge', help='Convert Decent Sampler to Deluge')
    ds2deluge.add_argument('input', type=Path, help='Input .dspreset or .dslibrary file')
    ds2deluge.add_argument('-o', '--output', type=Path, default=Path('./deluge_output'),
                          help='Output directory for XML files (default: ./deluge_output)')
    ds2deluge.add_argument('-s', '--samples-dir', default='SAMPLES/Multisamples',
                          help='Base path for samples in Deluge XML (default: SAMPLES/Multisamples)')
    ds2deluge.add_argument('--copy-samples', action='store_true',
                          help='Copy and organize sample files automatically')
    ds2deluge.add_argument('--samples-output', type=Path, default=None,
                          help='Where to copy samples (default: {output}/samples)')

    
    # Deluge to DS
    deluge2ds = subparsers.add_parser('deluge2ds', help='Convert Deluge to Decent Sampler')
    deluge2ds.add_argument('input', type=Path, help='Input Deluge .XML file')
    deluge2ds.add_argument('-o', '--output', type=Path, default=Path('./ds_output'),
                          help='Output directory (default: ./ds_output)')
    deluge2ds.add_argument('-s', '--samples-dir', type=Path, default=None,
                          help='Directory containing samples (optional)')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'ds2deluge':
            if not args.input.exists():
                print(f"Error: Input file not found: {args.input}")
                sys.exit(1)
            
            # Determine samples output directory
            samples_out = args.samples_output
            if args.copy_samples and not samples_out:
                samples_out = args.output / "samples"
            
            Converter.ds_to_deluge(args.input, args.output, args.samples_dir,
                                  args.copy_samples, samples_out)
            
            print("\n" + "="*60)
            print("Conversion complete!")
            print("="*60)
            
            if args.copy_samples:
                print(f"\nFiles created:")
                print(f"1. XML files: {args.output}/")
                print(f"2. Organized samples: {samples_out}/")
                print(f"\nNext steps:")
                print(f"1. Copy XML files from {args.output}/ to your Deluge's SYNTHS/ folder")
                print(f"2. Copy sample folders from {samples_out}/ to your Deluge's {args.samples_dir}/ folder")
            else:
                print(f"\nNext steps:")
                print(f"1. Copy the XML files from {args.output}/ to your Deluge's SYNTHS/ folder")
                print(f"2. Copy the sample files to your Deluge's {args.samples_dir}/ folder")
                print(f"   (maintaining the subfolder structure)")
                print(f"\nTip: Use --copy-samples to automatically organize sample files!")
            
        elif args.command == 'deluge2ds':
            if not args.input.exists():
                print(f"Error: Input file not found: {args.input}")
                sys.exit(1)
            
            Converter.deluge_to_ds(args.input, args.output, args.samples_dir)
            
            print("\n" + "="*60)
            print("Conversion complete!")
            print("="*60)
            print(f"\nNext steps:")
            print(f"1. The .dspreset file is in {args.output}/")
            print(f"2. Copy the sample files to the same directory as the .dspreset")
            print(f"3. Load the .dspreset in Decent Sampler")
            
    except Exception as e:
        print(f"\nError during conversion: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
