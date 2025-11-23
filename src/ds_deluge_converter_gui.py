#!/usr/bin/env python3
"""
Decent Sampler to Deluge Converter - GUI Version
GUI interface for converting Decent Sampler files to Deluge format
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinterdnd2 as tkdnd
from pathlib import Path
import threading
import queue
import sys
import os

# Import the converter functionality
from ds_deluge_converter import Converter


class ConverterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("DS Deluge Converter")
        self.root.geometry("800x600")
        
        # Queue for thread communication
        self.message_queue = queue.Queue()
        
        # List to store files to convert
        self.files_to_convert = []
        
        # Default settings
        self.output_dir = Path("./deluge_output")
        self.samples_dir = "SAMPLES/Multisamples"
        self.copy_samples = tk.BooleanVar(value=True)
        self.samples_output_dir = None
        
        self.setup_ui()
        self.check_queue()
    
    def setup_ui(self):
        """Setup the user interface"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="DS Deluge Converter", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Settings frame
        settings_frame = ttk.LabelFrame(main_frame, text="Settings", padding="10")
        settings_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        settings_frame.columnconfigure(1, weight=1)
        
        # Output directory
        ttk.Label(settings_frame, text="Output Directory:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.output_dir_var = tk.StringVar(value=str(self.output_dir))
        output_entry = ttk.Entry(settings_frame, textvariable=self.output_dir_var, width=50)
        output_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 5), pady=2)
        ttk.Button(settings_frame, text="Browse", 
                  command=self.browse_output_dir).grid(row=0, column=2, pady=2)
        
        # Samples directory path
        ttk.Label(settings_frame, text="Samples Path:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.samples_dir_var = tk.StringVar(value=self.samples_dir)
        samples_entry = ttk.Entry(settings_frame, textvariable=self.samples_dir_var, width=50)
        samples_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 5), pady=2)
        
        # Copy samples checkbox
        copy_samples_cb = ttk.Checkbutton(settings_frame, text="Copy and organize sample files", 
                                         variable=self.copy_samples)
        copy_samples_cb.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # File list frame
        files_frame = ttk.LabelFrame(main_frame, text="Files to Convert", padding="10")
        files_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        files_frame.columnconfigure(0, weight=1)
        files_frame.rowconfigure(0, weight=1)
        
        # Create treeview for file list
        self.file_tree = ttk.Treeview(files_frame, columns=("path",), show="tree headings")
        self.file_tree.heading("#0", text="File Name")
        self.file_tree.heading("path", text="Full Path")
        self.file_tree.column("#0", width=300)
        self.file_tree.column("path", width=400)
        
        # Scrollbar for treeview
        scrollbar = ttk.Scrollbar(files_frame, orient=tk.VERTICAL, command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=scrollbar.set)
        
        self.file_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Drag and drop setup
        self.file_tree.drop_target_register(tkdnd.DND_FILES)
        self.file_tree.dnd_bind('<<Drop>>', self.on_drop)
        
        # Buttons frame
        buttons_frame = ttk.Frame(files_frame)
        buttons_frame.grid(row=1, column=0, columnspan=2, pady=(10, 0))
        
        ttk.Button(buttons_frame, text="Add Files", 
                  command=self.add_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="Remove Selected", 
                  command=self.remove_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Clear All", 
                  command=self.clear_all).pack(side=tk.LEFT, padx=5)
        
        # Convert button and progress
        convert_frame = ttk.Frame(main_frame)
        convert_frame.grid(row=3, column=0, columnspan=3, pady=(0, 10))
        
        self.convert_button = ttk.Button(convert_frame, text="Convert All", 
                                        command=self.start_conversion)
        self.convert_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.progress = ttk.Progressbar(convert_frame, mode='indeterminate')
        self.progress.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Status/log frame
        log_frame = ttk.LabelFrame(main_frame, text="Status", padding="5")
        log_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # Text widget for status/log
        self.log_text = tk.Text(log_frame, height=8, wrap=tk.WORD)
        log_scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Initial status message
        self.log("Ready to convert files. Drag and drop .dslibrary files above or use 'Add Files' button.")
    
    def browse_output_dir(self):
        """Browse for output directory"""
        directory = filedialog.askdirectory(initialdir=self.output_dir_var.get())
        if directory:
            self.output_dir_var.set(directory)
            self.output_dir = Path(directory)
    
    def add_files(self):
        """Add files via file dialog"""
        files = filedialog.askopenfilenames(
            title="Select .dslibrary files",
            filetypes=[("DS Library files", "*.dslibrary"), ("All files", "*.*")]
        )
        for file_path in files:
            self.add_file_to_list(Path(file_path))
    
    def on_drop(self, event):
        """Handle drag and drop of files"""
        files = self.root.tk.splitlist(event.data)
        for file_path in files:
            path = Path(file_path)
            if path.suffix.lower() == '.dslibrary' or path.is_dir():
                self.add_file_to_list(path)
            else:
                self.log(f"Skipped non-library file: {path.name}")
    
    def add_file_to_list(self, file_path: Path):
        """Add a file to the conversion list"""
        if file_path in self.files_to_convert:
            self.log(f"File already in list: {file_path.name}")
            return
        
        if file_path.is_dir():
            # Add all .dslibrary files in directory
            dslibrary_files = list(file_path.glob("*.dslibrary"))
            if dslibrary_files:
                for lib_file in dslibrary_files:
                    if lib_file not in self.files_to_convert:
                        self.files_to_convert.append(lib_file)
                        self.file_tree.insert("", tk.END, text=lib_file.name, values=(str(lib_file),))
                self.log(f"Added {len(dslibrary_files)} files from directory: {file_path.name}")
            else:
                self.log(f"No .dslibrary files found in directory: {file_path.name}")
        else:
            self.files_to_convert.append(file_path)
            self.file_tree.insert("", tk.END, text=file_path.name, values=(str(file_path),))
            self.log(f"Added file: {file_path.name}")
    
    def remove_selected(self):
        """Remove selected files from the list"""
        selected_items = self.file_tree.selection()
        for item in selected_items:
            file_path = Path(self.file_tree.item(item)["values"][0])
            if file_path in self.files_to_convert:
                self.files_to_convert.remove(file_path)
            self.file_tree.delete(item)
        
        if selected_items:
            self.log(f"Removed {len(selected_items)} file(s)")
    
    def clear_all(self):
        """Clear all files from the list"""
        count = len(self.files_to_convert)
        self.files_to_convert.clear()
        self.file_tree.delete(*self.file_tree.get_children())
        if count > 0:
            self.log(f"Cleared {count} file(s)")
    
    def log(self, message: str):
        """Add a message to the log"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def start_conversion(self):
        """Start the conversion process in a separate thread"""
        if not self.files_to_convert:
            messagebox.showwarning("No Files", "Please add some .dslibrary files to convert.")
            return
        
        # Update settings from UI
        self.output_dir = Path(self.output_dir_var.get())
        self.samples_dir = self.samples_dir_var.get()
        
        # Determine samples output directory
        samples_out = None
        if self.copy_samples.get():
            samples_out = self.output_dir / "samples"
        
        # Disable convert button and start progress
        self.convert_button.config(state="disabled")
        self.progress.start()
        
        # Start conversion in separate thread
        thread = threading.Thread(
            target=self.convert_files_thread,
            args=(self.files_to_convert.copy(), self.output_dir, self.samples_dir, 
                  self.copy_samples.get(), samples_out),
            daemon=True
        )
        thread.start()
    
    def convert_files_thread(self, files: list, output_dir: Path, samples_dir: str, 
                           copy_samples: bool, samples_output_dir: Path):
        """Convert files in a separate thread"""
        try:
            self.message_queue.put(("log", f"Starting conversion of {len(files)} file(s)..."))
            self.message_queue.put(("log", f"Output directory: {output_dir}"))
            self.message_queue.put(("log", f"Copy samples: {copy_samples}"))
            self.message_queue.put(("log", "=" * 50))
            
            success_count = 0
            error_count = 0
            
            for i, file_path in enumerate(files, 1):
                try:
                    self.message_queue.put(("log", f"\n[{i}/{len(files)}] Processing: {file_path.name}"))
                    
                    # Redirect stdout to capture converter output
                    import io
                    import contextlib
                    
                    f = io.StringIO()
                    with contextlib.redirect_stdout(f):
                        Converter.ds_to_deluge(
                            file_path, output_dir, samples_dir,
                            copy_samples, samples_output_dir
                        )
                    
                    # Get the captured output
                    output = f.getvalue()
                    if output.strip():
                        self.message_queue.put(("log", output.strip()))
                    
                    success_count += 1
                    
                except Exception as e:
                    error_msg = f"Error converting {file_path.name}: {str(e)}"
                    self.message_queue.put(("log", error_msg))
                    error_count += 1
            
            # Final summary
            self.message_queue.put(("log", "\n" + "=" * 50))
            self.message_queue.put(("log", f"Conversion complete!"))
            self.message_queue.put(("log", f"Successfully converted: {success_count}"))
            if error_count > 0:
                self.message_queue.put(("log", f"Errors: {error_count}"))
            
            if copy_samples and success_count > 0:
                self.message_queue.put(("log", f"\nFiles created:"))
                self.message_queue.put(("log", f"1. XML files: {output_dir}/"))
                self.message_queue.put(("log", f"2. Organized samples: {samples_output_dir}/"))
                self.message_queue.put(("log", f"\nNext steps:"))
                self.message_queue.put(("log", f"1. Copy XML files to your Deluge's SYNTHS/ folder"))
                self.message_queue.put(("log", f"2. Copy sample folders to your Deluge's {samples_dir}/ folder"))
            
            self.message_queue.put(("done", success_count > 0))
            
        except Exception as e:
            self.message_queue.put(("log", f"Unexpected error: {str(e)}"))
            self.message_queue.put(("done", False))
    
    def check_queue(self):
        """Check for messages from the conversion thread"""
        try:
            while True:
                message_type, data = self.message_queue.get_nowait()
                
                if message_type == "log":
                    self.log(data)
                elif message_type == "done":
                    self.progress.stop()
                    self.convert_button.config(state="normal")
                    if data:  # Success
                        messagebox.showinfo("Success", "Conversion completed successfully!")
                    else:
                        messagebox.showerror("Error", "Conversion completed with errors. Check the log for details.")
                    
        except queue.Empty:
            pass
        
        # Schedule next check
        self.root.after(100, self.check_queue)


def main():
    """Main entry point for GUI"""
    try:
        # Create the main window
        root = tkdnd.TkinterDnD.Tk()
        app = ConverterGUI(root)
        
        # Start the GUI
        root.mainloop()
        
    except ImportError as e:
        if "tkinterdnd2" in str(e):
            print("Error: tkinterdnd2 is required for drag-and-drop functionality.")
            print("Install it with: pip install tkinterdnd2")
            sys.exit(1)
        else:
            raise


if __name__ == "__main__":
    main()
