import sys
import signal
import logging
import threading
from PyQt6.QtWidgets import QApplication
from .ui.main_window import MainWindow
from .audio.audio_processor import AudioProcessor

logger = logging.getLogger('PitchWiz')

def main():
    """Main entry point."""
    # Set up logging
    logging.basicConfig(
        level=logging.DEBUG,
        format='[%(asctime)s] %(levelname)s:%(name)s:%(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    try:
        logger.info("Starting PitchWiz")
        
        # Create QApplication instance
        app = QApplication(sys.argv)
        
        # Create main window
        window = MainWindow()
        
        # Create audio processor
        audio_processor = AudioProcessor()
        
        # Set up signal handlers
        def handle_signal(signum, frame):
            logger.info(f"Received signal {signum}")
            app.quit()
        
        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)
        
        # Start audio processing
        logger.info("Starting audio processing")
        audio_processor.start()
        
        # Connect audio processor to window
        def process_audio():
            try:
                logger.debug("Audio processing thread started")
                for pitch, midi in audio_processor._process_audio():
                    window.update_pitch(pitch, midi)
                    audio_processor.set_noise_gate_threshold(
                        window.get_noise_gate_threshold()
                    )
            except Exception as e:
                logger.error(f"Error processing audio: {e}")
            finally:
                logger.debug("Audio processing thread stopped")
        
        # Start audio processing in a separate thread
        audio_thread = threading.Thread(target=process_audio, daemon=True)
        audio_thread.start()
        
        # Show window and start event loop
        window.show()
        logger.info("Main window displayed")
        
        # Run the application
        exit_code = app.exec()
        
        # Cleanup
        logger.info("Application shutting down")
        audio_processor.stop()
        logger.info("Audio processor stopped")
        
        return exit_code
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())
