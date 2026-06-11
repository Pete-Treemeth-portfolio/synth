# Synth

Pete Treemeth\
treemeth@pdx.edu\
CS416p\
06/10/2026

## Project Description

This program is a monophonic software synthesizer. It plays notes using a sawtooth wave and a fixed attack-release envelope. The attack ramps the note volume up from zero over 10 milliseconds. The release ramps the note volume back down to zero over 10 milliseconds.

Since I do not have a physical MIDI controller, this program uses my aleatoric music generator as a software MIDI-style controller. The aleatoric part randomly generates notes, but instead of directly turning those notes into audio, it creates MIDI-style note on and note off events. Those events are then sent to the synth engine.

The synth responds to note on and note off events, converts MIDI note numbers into frequencies, and plays the notes through the computer speakers. A note on event with velocity 0 is treated like a note off event. The program ignores MIDI velocity except that a note on event with velocity 0 is treated like a note off event.

By default, the program plays the generated synth audio directly on the computer. If the --output option is used, the program writes the audio to a WAV file instead.

Note: SYNTH.mp4 is a short screen-recorded demo. For the clearest audio, run the program directly.

## Files Included

- synth.py - source code for the synthesizer
- README.md - this file
- SYNTH.mp4 - short demo video with audio

## How to Run

To play the generated synth audio directly:

- python synth.py

To generate a 5 second synth demo:

- python synth.py --duration 5

To print the MIDI-style note events:

- python synth.py --duration 5 --print-events

To write the synth audio to a WAV file:

- python synth.py --output SYNTH.wav --duration 5

To use a seed for repeatable output:

- python synth.py --output SYNTH.wav --duration 5 --seed 1

## Requirements

This program uses Python 3 and the following packages:

- pip install numpy sounddevice

Numpy is used to create and store audio samples.  
Sounddevice is used to play audio through the computer speakers.

## What I Implemented

- Monophonic software synthesizer
- Sawtooth wave generation
- Audio output at 48000 Hz
- Volume set to about -3 dBFS
- Fixed 10 millisecond attack envelope
- Fixed 10 millisecond release envelope
- MIDI-style note on and note off events
- Note on velocity 0 treated as note off
- MIDI velocity ignored otherwise
- Aleatoric software controller for use without a physical MIDI keyboard
- Direct playback by default
- WAV output using --output
- Mono 48000 Hz 16-bit WAV file output

## What Still Needs To Be Done

The synth is currently monophonic, so it only plays one note at a time. I did not implement the optional bonus features such as real MIDI device input, velocity-controlled volume, alternate waveforms, polyphony, a full ADSR envelope, filters, or MIDI control-change messages.