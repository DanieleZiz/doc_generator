import csv
import datetime
from pathlib import Path

class Auditor:
    def __init__(self, log_file="logs/generation_audit.csv"):
        self.log_file = Path(log_file)
        self._ensure_log_exists()

    def _ensure_log_exists(self):
        """Creates the log file with headers if it doesn't exist."""
        if not self.log_file.parent.exists():
            self.log_file.parent.mkdir(parents=True)
        
        if not self.log_file.exists():
            with open(self.log_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "timestamp", 
                    "input_file", 
                    "recipient", 
                    "non_safe", 
                    "output_file", 
                    "status", 
                    "error_message"
                ])

    def log_generation(self, input_file, recipient, non_safe, output_file, status="SUCCESS", error_message=""):
        """Logs a generation event."""
        with open(self.log_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                datetime.datetime.now().isoformat(),
                str(input_file),
                recipient if recipient else "INTERNAL",
                "YES" if non_safe else "NO",
                str(output_file),
                status,
                error_message
            ])
