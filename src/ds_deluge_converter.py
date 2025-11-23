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
import re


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
    
    @staticmethod
    def extract_number(value: str, default: float = 0.0) -> float:
        """Extract a number from a string that might contain non-numeric characters
        
        Args:
            value: String that might contain a number (e.g., "4db", "1.5", "-2.3")
            default: Default value if no number is found
            
        Returns:
            Extracted number as float, or default if no number found
        """
        if not value:
            return default
            
        # Try direct conversion first (most common case)
        try:
            return float(value)
        except ValueError:
            pass
        
        # Use regex to extract number (including decimals and negative)
        match = re.search(r'-?\d+\.?\d*', str(value))
        if match:
            try:
                return float(match.group())
            except ValueError:
                pass
        
        # If no number found, return default
        return default
    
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
                    'volume': self.extract_number(group.get('volume', '0'), 0.0),
                    'pan': self.extract_number(group.get('pan', '0'), 0.0),
                    'samples': []
                }
                
                for sample in group.findall('sample'):
                    sample_data = {
                        'path': sample.get('path', ''),
                        'rootNote': int(self.extract_number(sample.get('rootNote', '60'), 60)),
                        'loNote': int(self.extract_number(sample.get('loNote', sample.get('rootNote', '0')), 0)),
                        'hiNote': int(self.extract_number(sample.get('hiNote', sample.get('rootNote', '127')), 127)),
                        'loVel': int(self.extract_number(sample.get('loVel', '0'), 0)),
                        'hiVel': int(self.extract_number(sample.get('hiVel', '127'), 127)),
                        'volume': self.extract_number(sample.get('volume', '0'), 0.0),
                        'pan': self.extract_number(sample.get('pan', '0'), 0.0),
                        'tuning': self.extract_number(sample.get('tuning', '0'), 0.0),
                        'start': int(self.extract_number(sample.get('start', '0'), 0)),
                        'end': int(self.extract_number(sample.get('end', '-1'), -1)),
                        'loopEnabled': sample.get('loopEnabled', 'false').lower() == 'true',
                        'loopStart': int(self.extract_number(sample.get('loopStart', '0'), 0)),
                        'loopEnd': int(self.extract_number(sample.get('loopEnd', '-1'), -1)),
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
            # Create subfolder named after the library
            library_name = ds_preset_path.stem
            library_output_dir = output_dir / library_name
            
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
            print(f"Creating library folder: {library_name}")
            
            # Adjust samples output directory for library
            library_samples_output = None
            if copy_samples and samples_output_dir:
                library_samples_output = samples_output_dir / library_name
            
            # Convert each preset
            for preset_file in dspreset_files:
                Converter._convert_single_preset(
                    preset_file, library_output_dir, samples_base_dir, temp_dir,
                    copy_samples, library_samples_output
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
    


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Convert Decent Sampler presets to Deluge multisample format'
    )
    
    parser.add_argument('input', type=Path, help='Input .dspreset file, .dslibrary file, or directory containing .dslibrary files')
    parser.add_argument('-o', '--output', type=Path, default=Path('./deluge_output'),
                       help='Output directory for XML files (default: ./deluge_output)')
    parser.add_argument('-s', '--samples-dir', default='SAMPLES/Multisamples',
                       help='Base path for samples in Deluge XML (default: SAMPLES/Multisamples)')
    parser.add_argument('--copy-samples', action='store_true',
                       help='Copy and organize sample files automatically')
    parser.add_argument('--samples-output', type=Path, default=None,
                       help='Where to copy samples (default: {output}/samples)')
    
    args = parser.parse_args()
    
    try:
        if not args.input.exists():
            print(f"Error: Input path not found: {args.input}")
            sys.exit(1)
        
        # Determine samples output directory
        samples_out = args.samples_output
        if args.copy_samples and not samples_out:
            samples_out = args.output / "samples"
        
        # Check if input is a directory
        if args.input.is_dir():
            # Find all .dslibrary files in the directory
            dslibrary_files = list(args.input.glob("*.dslibrary"))
            
            if not dslibrary_files:
                print(f"Error: No .dslibrary files found in directory: {args.input}")
                sys.exit(1)
            
            print(f"Found {len(dslibrary_files)} .dslibrary files in directory")
            print("="*60)
            
            # Process each .dslibrary file
            for library_file in dslibrary_files:
                print(f"\nProcessing library: {library_file.name}")
                print("-" * 40)
                Converter.ds_to_deluge(library_file, args.output, args.samples_dir,
                                      args.copy_samples, samples_out)
        else:
            # Single file
            Converter.ds_to_deluge(args.input, args.output, args.samples_dir,
                                  args.copy_samples, samples_out)
        
        print("\n" + "="*60)
        print("Conversion complete!")
        print("="*60)
        
        if args.copy_samples:
            print(f"\nFiles created:")
            print(f"1. XML files: {args.output}/")
            print(f"   (Libraries are organized in subfolders)")
            print(f"2. Organized samples: {samples_out}/")
            print(f"\nNext steps:")
            print(f"1. Copy XML files from {args.output}/ to your Deluge's SYNTHS/ folder")
            print(f"   (You can copy entire library subfolders to maintain organization)")
            print(f"2. Copy sample folders from {samples_out}/ to your Deluge's {args.samples_dir}/ folder")
        else:
            print(f"\nNext steps:")
            print(f"1. Copy the XML files from {args.output}/ to your Deluge's SYNTHS/ folder")
            print(f"   (Libraries are organized in subfolders for easy management)")
            print(f"2. Copy the sample files to your Deluge's {args.samples_dir}/ folder")
            print(f"   (maintaining the subfolder structure)")
            print(f"\nTip: Use --copy-samples to automatically organize sample files!")
        
    except Exception as e:
        print(f"\nError during conversion: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
