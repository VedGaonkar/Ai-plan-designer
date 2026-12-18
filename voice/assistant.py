import io, os, wave


def listen():
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Voice transcription requires OPENAI_API_KEY")
    import sounddevice as sd
    from openai import OpenAI
    from config import TRANSCRIBE

    data = sd.rec(16000 * 8, samplerate=16000, channels=1, dtype="int16", blocking=True)
    audio = io.BytesIO()
    with wave.open(audio, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(16000)
        f.writeframes(data.tobytes())
    return (
        OpenAI(timeout=40, max_retries=1)
        .audio.transcriptions.create(
            model=TRANSCRIBE, file=("command.wav", audio.getvalue(), "audio/wav")
        )
        .text
    )


def speak(text):
    import win32com.client

    speaker = win32com.client.Dispatch("SAPI.SpVoice")
    speaker.Speak(text[:350], 16)  # plain text, never SSML
