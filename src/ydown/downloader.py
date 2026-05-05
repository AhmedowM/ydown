import os
import sys
import yt_dlp

class YDownLogger:
    def __init__(self, log_file="ydown.log"):
        self.log_file = os.path.abspath(log_file)
        self.downloaded_files = []
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        with open(self.log_file, "w", encoding="utf-8") as f:
            f.write("--- Session started ---\n")

    def _log_to_file(self, msg):
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception:
            pass

    def debug(self, msg):
        self._log_to_file(f"DEBUG: {msg}")
        if msg.startswith('[download] Destination: '):
            file = msg.replace('[download] Destination: ', '').strip()
            self.downloaded_files.append(file)
        
        # Only show progress lines (contain [download] and %)
        if '[download]' in msg and '%' in msg:
            sys.stdout.write(f"\r\033[K{msg}")
            sys.stdout.flush()

    def warning(self, msg):
        self._log_to_file(f"WARNING: {msg}")
        sys.stdout.write(f"\n  ⚠️ {msg}\n")
        sys.stdout.flush()

    def error(self, msg):
        self._log_to_file(f"ERROR: {msg}")
        sys.stdout.write(f"\n  ❌ {msg}\n")
        sys.stdout.flush()

    def info(self, msg):
        self._log_to_file(f"INFO: {msg}")

    def clear_line(self):
        sys.stdout.write("\r\033[K")
        sys.stdout.flush()

class Downloader:
    def __init__(self, dryrun=False, logger=None, subtitles=False):
        self.dryrun = dryrun
        self.logger = logger or YDownLogger()
        self.subtitles = subtitles

    def get_common_opts(self, output_dir):
        os.makedirs(output_dir, exist_ok=True)
        opts = {
            'ignoreerrors': True,
            'no_warnings': True,
            'download_archive': os.path.join(output_dir, 'archive.txt'),
            'simulate': self.dryrun,
            'windowsfilenames': True,
            'logger': self.logger,
            'quiet': False,
            'writesubtitles': self.subtitles,
            'writeautomaticsub': self.subtitles,
            # Internal default: always use node for JS runtimes
            'js_runtimes': {'node': {}},
        }
        if self.subtitles:
            opts['postprocessors'] = opts.get('postprocessors', [])
            opts['postprocessors'].append({'key': 'FFmpegEmbedSubtitle'})
        return opts

    def download(self, links, output_dir, ydl_opts):
        opts = {**self.get_common_opts(output_dir), **ydl_opts}
        
        def progress_hook(d):
            if d['status'] == 'finished':
                self.logger.downloaded_files.append(d['filename'])
        opts['progress_hooks'] = [progress_hook]
        
        with yt_dlp.YoutubeDL(opts) as ydl:
            for link in links:
                try:
                    info = ydl.extract_info(link, download=True)
                    if info:
                        expected = ydl.prepare_filename(info)
                        self.logger.downloaded_files.append(expected)
                except Exception as e:
                    self.logger.error(f"Error processing {link}: {e}")
                finally:
                    self.logger.clear_line()
        
        return []

class VideoDownloader(Downloader):
    def run(self, links, quality='1080'):
        output_dir = os.path.join(os.getcwd(), 'downloads', 'youtube')
        format_str = 'bestvideo+bestaudio/best' if quality == 'best' else \
                     f'bestvideo[height={quality}]+bestaudio/best[height={quality}]/best'
        
        ydl_opts = {
            'format': format_str,
            'merge_output_format': 'mp4',
            'outtmpl': os.path.join(output_dir, '%(title).80s.%(ext)s'),
        }
        return self.download(links, output_dir, ydl_opts)

class MusicDownloader(Downloader):
    def run(self, links, audio_format='mp3', quality='0'):
        output_dir = os.path.join(os.getcwd(), 'downloads', 'youtube_music')
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(output_dir, '%(artist,uploader)s - %(title).80s.%(ext)s'),
        }
        
        # Merge Music specific postprocessors with common ones
        common_opts = self.get_common_opts(output_dir)
        postprocessors = common_opts.get('postprocessors', [])
        postprocessors.extend([
            {
                'key': 'FFmpegExtractAudio',
                'preferredcodec': audio_format,
                'preferredquality': quality
            },
            {'key': 'FFmpegMetadata'},
            {'key': 'EmbedThumbnail'}
        ])
        
        ydl_opts['postprocessors'] = postprocessors
        ydl_opts['writethumbnail'] = True
        
        return self.download(links, output_dir, ydl_opts)
