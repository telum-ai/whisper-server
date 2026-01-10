"""
Streaming transcription module for real-time audio processing.
Uses HuggingFace transformers with chunked processing.
"""
import numpy as np
import librosa
import logging
from typing import Optional, Dict, Any
from collections import deque
import torch

logger = logging.getLogger(__name__)


class AudioStreamProcessor:
    """
    Processes streaming audio chunks for real-time transcription.
    Maintains an audio buffer and handles chunked transcription.
    """
    
    SAMPLING_RATE = 16000
    
    def __init__(
        self,
        asr_pipeline,
        language: str = "no",
        task: str = "transcribe",
        chunk_length_s: float = 30.0,
        min_chunk_length_s: float = 1.0
    ):
        """
        Initialize the audio stream processor.
        
        Args:
            asr_pipeline: HuggingFace transformers ASR pipeline
            language: Language code for transcription
            task: Task type ('transcribe' or 'translate')
            chunk_length_s: Maximum chunk length for processing in seconds
            min_chunk_length_s: Minimum chunk length before processing
        """
        self.asr_pipeline = asr_pipeline
        self.language = language
        self.task = task
        self.chunk_length_s = chunk_length_s
        self.min_chunk_length_s = min_chunk_length_s
        
        # Audio buffer to accumulate chunks
        self.audio_buffer = np.array([], dtype=np.float32)
        
        # Track processed audio to avoid re-transcribing
        self.processed_samples = 0
        
        # Store context for continuity
        self.previous_text = ""
        
        # Track if we've finished receiving audio
        self.finished = False
        
        logger.info(
            f"AudioStreamProcessor initialized: "
            f"chunk_length={chunk_length_s}s, "
            f"min_chunk={min_chunk_length_s}s, "
            f"language={language}"
        )
    
    def add_audio_chunk(self, audio_data: bytes) -> None:
        """
        Add raw audio bytes to the buffer.
        
        Args:
            audio_data: Raw audio bytes (16-bit PCM, mono, 16kHz)
        """
        # Convert bytes to numpy array (int16)
        audio_int16 = np.frombuffer(audio_data, dtype=np.int16)
        
        # Convert to float32 normalized to [-1, 1]
        audio_float32 = audio_int16.astype(np.float32) / 32768.0
        
        # Append to buffer
        self.audio_buffer = np.concatenate([self.audio_buffer, audio_float32])
        
        logger.debug(
            f"Added {len(audio_float32)} samples, "
            f"buffer size: {len(self.audio_buffer)} samples "
            f"({len(self.audio_buffer) / self.SAMPLING_RATE:.2f}s)"
        )
    
    def should_process(self) -> bool:
        """
        Check if we have enough audio to process.
        
        Returns:
            True if we should process the current buffer
        """
        buffer_duration = len(self.audio_buffer) / self.SAMPLING_RATE
        return buffer_duration >= self.min_chunk_length_s
    
    def process_chunk(self) -> Optional[Dict[str, Any]]:
        """
        Process the current audio buffer and return transcription.
        
        Returns:
            Dictionary with transcription result or None if not ready
        """
        if not self.should_process():
            return None
        
        buffer_duration = len(self.audio_buffer) / self.SAMPLING_RATE
        logger.info(f"Processing {buffer_duration:.2f}s of audio")
        
        try:
            # Determine how much audio to process
            max_samples = int(self.chunk_length_s * self.SAMPLING_RATE)
            audio_to_process = self.audio_buffer[:max_samples]
            
            # Transcribe the audio chunk
            result = self.asr_pipeline(
                audio_to_process,
                return_timestamps=True,
                generate_kwargs={
                    'task': self.task,
                    'language': self.language
                }
            )
            
            # Extract text and timestamps
            text = result.get("text", "").strip()
            chunks = result.get("chunks", [])
            
            # Calculate timing information
            start_time = self.processed_samples / self.SAMPLING_RATE
            end_time = start_time + len(audio_to_process) / self.SAMPLING_RATE
            
            # Update processed samples count
            samples_processed = len(audio_to_process)
            self.processed_samples += samples_processed
            
            # Remove processed audio from buffer, keep some overlap for context
            overlap_samples = int(1.0 * self.SAMPLING_RATE)  # 1 second overlap
            if len(self.audio_buffer) > samples_processed:
                self.audio_buffer = self.audio_buffer[samples_processed - overlap_samples:]
                self.processed_samples -= overlap_samples
            else:
                self.audio_buffer = np.array([], dtype=np.float32)
            
            # Only return if we got new text
            if text and text != self.previous_text:
                # Check if text is a continuation of previous
                is_continuation = text.startswith(self.previous_text)
                
                if is_continuation:
                    # Extract only the new part
                    new_text = text[len(self.previous_text):].strip()
                else:
                    new_text = text
                
                self.previous_text = text
                
                if new_text:
                    return {
                        "text": new_text,
                        "start": start_time,
                        "end": end_time,
                        "is_final": self.finished and len(self.audio_buffer) == 0
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Error processing audio chunk: {e}", exc_info=True)
            return None
    
    def finish(self) -> Optional[Dict[str, Any]]:
        """
        Process any remaining audio in the buffer.
        
        Returns:
            Final transcription result or None
        """
        self.finished = True
        
        if len(self.audio_buffer) > 0:
            # Force process whatever is left
            self.min_chunk_length_s = 0
            return self.process_chunk()
        
        return None
    
    def reset(self) -> None:
        """Reset the processor state."""
        self.audio_buffer = np.array([], dtype=np.float32)
        self.processed_samples = 0
        self.previous_text = ""
        self.finished = False
        logger.info("Processor reset")

