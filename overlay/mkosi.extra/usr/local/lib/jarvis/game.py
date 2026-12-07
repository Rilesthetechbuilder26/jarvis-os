# Music game — guess the song (Jarvis OS)
#
# Status: DESIGN + logic, untested on a Dot. Written 2026-12-04.
#
# The game Riley asked for: Jarvis plays a short part of a song from
# Spotify, Riley guesses the name or the singer, Jarvis keeps score.
#
# How a round works:
#   1. Jarvis picks a track from Riley's Spotify (a playlist Riley
#      names, or his liked songs). See spotify.py.
#   2. Jarvis plays the first 10 seconds on the Dot (librespot is the
#      Spotify Connect device), then pauses.
#   3. Jarvis asks: "Guess the song, Mr Stark — the name, or the singer?"
#   4. Riley answers by voice. The brain sends the answer to
#      game.py, which checks it against the title and the artist.
#   5. Right: +1 point, Jarvis says so (MP3 clip "correct"), next
#      round. Wrong: Jarvis says so (clip "wrong-answer"), Riley gets
#      one more try, then Jarvis tells him the answer.
#   6. After 5 rounds, Jarvis reads the score: "You got 4 out of 5,
#      Mr Stark."
#
# The scoring logic in game.py is real and checked. The Spotify part
# in spotify.py is written but untested: it needs Riley's Spotify
# login, a Premium account, an OAuth token, and the Dot visible as a
# Spotify Connect device. Those are weekend steps (docs/SPOTIFY.md).
# If the Web API step fails at the weekend, the v1 fallback is: the
# game plays tracks from a named playlist in order, instead of
# picking at random.
#
# The brain (Gemini, via the Jarvis prompt in config/) runs the
# conversation. game.py only keeps the score and checks answers, so
# the brain cannot mark a wrong answer right by accident.

"""Guess the song — scoring and round logic. Standard library only."""

import re

ROUNDS_PER_GAME = 5
MAX_TRIES_PER_ROUND = 2
SNIPPET_SECONDS = 10


def normalise(text):
    """Lowercase, drop punctuation, collapse spaces — for comparing guesses."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class Round:
    def __init__(self, title, artist):
        self.title = title
        self.artist = artist
        self.tries = 0

    def check(self, guess):
        """Check one guess. Returns (correct, message)."""
        self.tries += 1
        guess = normalise(guess)
        if not guess:
            return False, "I did not hear a guess, sir."
        title = normalise(self.title)
        if title in guess or (len(guess) >= 3 and guess in title):
            return True, "Correct, Mr Stark. It is %s." % self.title
        artist = normalise(self.artist)
        if artist in guess or (len(guess) >= 3 and guess in artist):
            return True, "Correct, Mr Stark. That is %s." % self.artist
        if self.tries >= MAX_TRIES_PER_ROUND:
            return False, ("Not quite, sir. It was %s by %s."
                           % (self.title, self.artist))
        return False, "Not quite, sir. One more try."


class Game:
    def __init__(self, tracks):
        """tracks: a list of (title, artist) tuples, in play order."""
        self.tracks = list(tracks)
        self.round_number = 0
        self.score = 0
        self.current = None

    def start_round(self):
        """Start the next round. Returns the track to play, or None."""
        if self.round_number >= ROUNDS_PER_GAME or self.round_number >= len(self.tracks):
            return None
        title, artist = self.tracks[self.round_number]
        self.current = Round(title, artist)
        self.round_number += 1
        return title, artist

    def guess(self, text):
        """Score one guess for the current round. Returns (correct, message)."""
        if self.current is None:
            return False, "No round is playing, sir. Say: Hey Jarvis, play the music game."
        correct, message = self.current.check(text)
        if correct:
            self.score += 1
            self.current = None
        elif self.current.tries >= MAX_TRIES_PER_ROUND:
            self.current = None
        return correct, message

    def final_score(self):
        return "You got %d out of %d, Mr Stark." % (self.score, self.round_number)
