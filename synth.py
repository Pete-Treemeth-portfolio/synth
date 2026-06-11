# Pete Treemeth, treemeth@pdx.edu, CS416p, Synth

# This program is a monophonic software synthesizer.
# It plays notes using a sawtooth wave and a fixed attack-release envelope.
# The attack time is 10 milliseconds, and the release time is 10 milliseconds.

# Since I do not have a physical MIDI controller, this program uses the
# aleatoric program from the previous assignment as a software MIDI-style
# controller. The aleatoric part creates note-on and note-off events, and
# those events are sent into the synthesizer.

# The program ignores MIDI velocity except for one required case:
# a note-on event with velocity 0 is treated as a note-off event.


import argparse
import random
import wave
from dataclasses import dataclass
import numpy as np



# Sample rate for the audio.
SAMPLE_RATE = 48000



# The attack and release times are both 10 milliseconds.
ATTACK_TIME = 0.010
RELEASE_TIME = 0.010



# -3 dBFS is about 0.708 of full scale.
PEAK_AMPLITUDE = 10 ** (-3 / 20)



# Each letter represents one four-measure loop.
# Repeated letters reuse the same chord loop.
SONG_STRUCTURES = [
    "AABB/CC",
    "ABAB/CD",
    "AB/CDDD"
]



# Each chord lasts one measure.
CHORD_LOOPS = [
    ["I", "IV", "ii", "V"],
    ["I", "vi", "ii", "V"],
    ["I", "iii", "IV", "iv"],
    ["I", "V", "ii", "V"],
    ["I", "vi", "IV", "V"],
    ["IV", "I", "vi", "IV"],
    ["I", "V", "vi", "I"],
    ["I", "IV", "iv", "I"],
    ["IV", "V", "I", "I"],
    ["vi", "IV", "I", "V"],
]



# Chord definitions using semitone offsets from the key note.
CHORDS = {
    "I":   [0, 4, 7],
    "ii":  [2, 5, 9],
    "iii": [4, 7, 11],
    "IV":  [5, 9, 12],
    "V":   [7, 11, 14],
    "vi":  [9, 12, 16],
    "iv":  [5, 8, 12],
}



# Used to print MIDI note numbers in a readable way.
NOTE_NAMES = [
    "C", "C#", "D", "D#", "E", "F",
    "F#", "G", "G#", "A", "A#", "B"
]



# Semitone offsets for a major scale.
# This gives the first octave of the key's major scale.
SCALE_OFFSETS = [0, 2, 4, 5, 7, 9, 11, 12]



# This data class stores one MIDI-style key event.
# kind should be either "note_on" or "note_off".
@dataclass
class MidiEvent:
    time: float
    kind: str
    note: int
    velocity: int



# This class stores the current state of the monophonic synth.
# It only plays one note at a time.
class MonoSynth:
    def __init__(self):
        self.current_note = None
        self.frequency = 440.0
        self.phase = 0.0

        self.envelope_state = "idle"
        self.envelope_level = 0.0

        self.attack_samples = max(1, int(ATTACK_TIME * SAMPLE_RATE))
        self.release_samples = max(1, int(RELEASE_TIME * SAMPLE_RATE))

        self.release_start_level = 0.0
        self.release_count = 0



    # This function starts a note.
    # A note-on event with velocity 0 is treated as a note-off event.
    def note_on(self, note, velocity):
        if velocity == 0:
            self.note_off(note)
            return

        self.current_note = note
        self.frequency = midi_to_freq(note)
        self.phase = 0.0

        self.envelope_level = 0.0
        self.envelope_state = "attack"



    # This function starts the release part of the envelope.
    def note_off(self, note):
        if self.current_note != note:
            return

        self.release_start_level = self.envelope_level
        self.release_count = 0
        self.envelope_state = "release"



    # This function handles one MIDI-style event.
    def handle_event(self, event):
        if event.kind == "note_on":
            self.note_on(event.note, event.velocity)
        elif event.kind == "note_off":
            self.note_off(event.note)



    # This function creates one sawtooth sample.
    # The phase value moves from 0 to 1 over one cycle.
    def sawtooth_sample(self):
        sample = 2.0 * self.phase - 1.0

        self.phase += self.frequency / SAMPLE_RATE
        self.phase %= 1.0

        return sample



    # This function creates the next audio sample from the synth.
    # It also updates the attack or release envelope.
    def next_sample(self):
        if self.envelope_state == "idle":
            return 0.0

        sample = self.sawtooth_sample()
        sample *= PEAK_AMPLITUDE
        sample *= self.envelope_level

        if self.envelope_state == "attack":
            self.envelope_level += 1.0 / self.attack_samples

            if self.envelope_level >= 1.0:
                self.envelope_level = 1.0
                self.envelope_state = "sustain"

        elif self.envelope_state == "release":
            self.release_count += 1

            if self.release_count >= self.release_samples:
                self.envelope_level = 0.0
                self.envelope_state = "idle"
                self.current_note = None
            else:
                remaining = 1.0 - (self.release_count / self.release_samples)
                self.envelope_level = self.release_start_level * remaining

        return sample



# Converts a MIDI note number into a frequency in Hz.
# MIDI note 69 is A4, which is 440 Hz.
def midi_to_freq(midi_note):
    return 440.0 * (2 ** ((midi_note - 69) / 12))



# Converts a MIDI note number into a readable note name.
def midi_to_name(midi_note):
    name = NOTE_NAMES[midi_note % 12]
    octave = midi_note // 12 - 1

    return f"{name}{octave}"



# This function randomly chooses one of the allowed song structures.
# The slash separates the verse and chorus sections.
def choose_song_structure():
    structure = random.choice(SONG_STRUCTURES)

    verse, chorus = structure.split("/")

    return structure, verse, chorus



# This function assigns a different chord loop to each letter in the song structure.
# If the structure is AABB/CC, then A, B, and C each get their own chord loop.
# random.sample is used so that no two labels get the same loop.
def assign_chord_loops(structure):
    labels = []

    for char in structure:
        if char.isalpha() and char not in labels:
            labels.append(char)

    selected_loops = random.sample(CHORD_LOOPS, len(labels))

    label_to_loop = {}

    for label, loop in zip(labels, selected_loops):
        label_to_loop[label] = loop

    return label_to_loop



# This function returns the notes in the first octave of the key's major scale.
# The notes are returned as MIDI note numbers.
def get_major_scale_notes(key_midi):
    scale_notes = []

    for offset in SCALE_OFFSETS:
        scale_notes.append(key_midi + offset)

    return scale_notes



# This function returns the notes in a chord as MIDI note numbers.
# This chord is based on the current key.
def get_chord_notes(key_midi, chord_name):
    chord_notes = []

    for offset in CHORDS[chord_name]:
        chord_notes.append(key_midi + offset)

    return chord_notes



# This function returns the chord notes that are also inside the major scale.
# Melody notes should stay in the first octave of the song's major scale.
def get_chord_notes_for_melody(key_midi, chord_name):
    scale_notes = get_major_scale_notes(key_midi)
    chord_notes = get_chord_notes(key_midi, chord_name)

    valid_chord_notes = []

    for note in chord_notes:
        if note in scale_notes:
            valid_chord_notes.append(note)

    if len(valid_chord_notes) == 0:
        return scale_notes

    return valid_chord_notes



# This function chooses one melody note for the current chord.
# There is an 80% chance of choosing from the current chord, and a
# 20% chance of choosing from the major scale.
def choose_melody_note(key_midi, chord_name):
    scale_notes = get_major_scale_notes(key_midi)
    chord_notes = get_chord_notes_for_melody(key_midi, chord_name)

    if random.random() < 0.8:
        return random.choice(chord_notes)

    return random.choice(scale_notes)



# This function generates MIDI-style note events.
# It uses the aleatoric song idea to choose the structure, chords, key, and tempo.
# Instead of directly creating audio, it creates note-on and note-off events.
def generate_midi_events(duration):
    structure, verse, chorus = choose_song_structure()
    label_to_loop = assign_chord_loops(structure)

    # A3 is MIDI 57, and A4 is MIDI 69.
    key_midi = random.randint(57, 69)

    # Tempo from 80 to 160 BPM.
    tempo = random.randint(80, 160)

    beat_duration = 60.0 / tempo
    eighth_duration = beat_duration / 2.0
    note_duration = eighth_duration * 0.85

    events = []

    current_time = 0.0

    sections = [
        verse,
        chorus
    ]

    while current_time < duration:
        for section_labels in sections:
            for label in section_labels:
                chord_loop = label_to_loop[label]

                for chord_name in chord_loop:
                    # There are 8 eighth notes in one measure.
                    for slot in range(8):
                        if current_time >= duration:
                            break

                        melody_note = choose_melody_note(key_midi, chord_name)

                        events.append(
                            MidiEvent(
                                time=current_time,
                                kind="note_on",
                                note=melody_note,
                                velocity=64
                            )
                        )

                        events.append(
                            MidiEvent(
                                time=current_time + note_duration,
                                kind="note_off",
                                note=melody_note,
                                velocity=64
                            )
                        )

                        current_time += eighth_duration

                    if current_time >= duration:
                        break

                if current_time >= duration:
                    break

            if current_time >= duration:
                break

    song_info = {
        "structure": structure,
        "key": midi_to_name(key_midi),
        "tempo": tempo,
        "label_to_loop": label_to_loop,
        "duration": duration
    }

    events.sort(key=lambda event: event.time)

    return events, song_info



# This function converts the MIDI-style events into audio samples.
# Key events are processed between sample outputs.
def render_audio(events, duration):
    synth = MonoSynth()

    total_samples = int(duration * SAMPLE_RATE)
    audio = np.zeros(total_samples, dtype=np.float32)

    event_index = 0

    for sample_index in range(total_samples):
        sample_time = sample_index / SAMPLE_RATE

        while event_index < len(events) and events[event_index].time <= sample_time:
            synth.handle_event(events[event_index])
            event_index += 1

        audio[sample_index] = synth.next_sample()

    return audio



# This function writes the generated audio to a WAV file.
# The output is mono, 48000 samples per second, and 16-bit.
def write_wav(filename, audio):
    clipped_audio = np.clip(audio, -1.0, 1.0)
    int_audio = (clipped_audio * 32767).astype(np.int16)

    with wave.open(filename, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(int_audio.tobytes())



# This function plays the generated audio directly on the computer.
# This is used when the user does not provide --output.
def play_audio(audio):
    try:
        import sounddevice as sd
    except ImportError:
        print("sounddevice is not installed.")
        print("Use --output SYNTH.wav instead.")
        return

    sd.play(audio, SAMPLE_RATE)
    sd.wait()



# This function prints the random choices used to generate the MIDI events.
# This helps show the structure, key, tempo, and chord loops.
def print_song_info(song_info):
    print("Generated synth demo")
    print(f"Song structure: {song_info['structure']}")
    print(f"Key: {song_info['key']}")
    print(f"Tempo: {song_info['tempo']} BPM")
    print()

    print("Chord loops:")

    for label, loop in song_info["label_to_loop"].items():
        print(f"{label}: {'-'.join(loop)}")

    print()



# This function prints the first few MIDI-style events.
# This helps show that the aleatoric part is acting like a controller.
def print_event_preview(events):
    print("First MIDI-style events:")

    for event in events[:24]:
        print(
            f"{event.time:6.3f}s  "
            f"{event.kind:8s}  "
            f"{midi_to_name(event.note):4s}  "
            f"velocity={event.velocity}"
        )

    if len(events) > 24:
        print(f"... {len(events) - 24} more events")

    print()



# This function reads the command-line arguments.
# --output writes the audio to a WAV file instead of playing it.
# --seed makes the random choices repeatable for testing.
# --duration chooses how long the synth demo should be.
# --print-events prints the first few MIDI-style events.
def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate a monophonic sawtooth synth demo."
    )

    parser.add_argument(
        "--output",
        metavar="FILENAME.wav",
        help="Write output to a WAV file instead of playing directly."
    )

    parser.add_argument(
        "--seed",
        type=int,
        help="Set random seed for output."
    )

    parser.add_argument(
        "--duration",
        type=float,
        default=5.0,
        help="Set the length of the synth demo in seconds."
    )

    parser.add_argument(
        "--print-events",
        action="store_true",
        help="Print the generated MIDI-style note events."
    )

    return parser.parse_args()



# When the program runs, it creates MIDI-style events, renders them with the
# synth engine, and then either plays the audio or writes it to a WAV file.
def main():
    args = parse_args()

    if args.seed is not None:
        random.seed(args.seed)
        np.random.seed(args.seed)

    events, song_info = generate_midi_events(args.duration)

    print_song_info(song_info)

    if args.print_events:
        print_event_preview(events)

    audio = render_audio(events, args.duration)

    if args.output:
        write_wav(args.output, audio)
        print(f"Wrote WAV file: {args.output}")
    else:
        play_audio(audio)



if __name__ == "__main__":
    main()