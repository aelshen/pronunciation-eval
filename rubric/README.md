# Full-turn pronunciation rubric

Open the [interactive rubric](https://aelshen.github.io/pronunciation-eval/rubric/index.html) or open **rubric/index.html** offline. Choose **Human or LLM judgment** or **Programmatic checks** in the sidebar. The practice audio is embedded. Use the [annotation pilot](https://aelshen.github.io/pronunciation-eval/reports/demo/annotation.html) to download ratings. Both pages work offline.

The transcript and guide stay visible. Reviewers can replay the complete reply. Use the first impression when answering questions about intelligibility. Keep these assisted judgments separate from unaided listening tests.

## Criteria

| Rule | Criterion | When to answer |
|---|---|---|
| Pronunciation accuracy | [1.1 Contextual reading](1.1-contextual-reading.md) | Replay with references |
| | [1.2 Sound accuracy](1.2-sound-accuracy.md) | Replay with references |
| | [1.3 Word stress](1.3-word-stress.md) | Replay with references |
| Intelligibility | [2.1 Speech clarity](2.1-speech-clarity.md) | First impression |
| | [2.2 Listening effort](2.2-listening-effort.md) | First impression, diagnostic only |
| Clarity of meaning | [3.1 Coherence](3.1-coherence.md) | Use the available context |
| | [3.2 Ambiguity](3.2-ambiguity.md) | Use the available context |
| | [3.3 Actionability](3.3-actionability.md) | Use the available context |

Each question covers the full reply. A failed required check fails the turn. [The framework](../FRAMEWORK.md) defines grading, severity and optional observations. The existing automatic benchmark cannot assign these full-turn ratings.

## Practice material

The cases teach conditional decisions. Check what was actually said before using any recording to train reviewers. Human listeners have yet to verify the example rulings and draft guides. The effort examples describe possible reactions. No human ratings are implied.

The original scripts and controlled edits come from the existing Kokoro runs. The two additional examples use the same local voice. [The synthesis requests](audio/requests.json) document the stress contrast and the Boulevard example. Route context is simulated and labeled on the page. There are no driver recordings.

Reserve disclosed examples and their close variants for practice. Keep them out of blind evaluation and training. The pilot excludes practice words and their other readings.

## Updating the page

From the repository root, edit the numbered Markdown files. The headings and questions follow [FRAMEWORK.md](../FRAMEWORK.md). The page takes its sidebar order from that file. The view source lives in [view](view/). Rebuild and verify with the existing Python environment.

~~~bash
export HF_HUB_OFFLINE=1
.venv/bin/python rubric/build.py
.venv/bin/python rubric/build.py --check
~~~

The builder checks the questions, answer order, worked case coverage, source lines, scripts and available WAVs. It uses the embedded copy if an ignored WAV is absent. With no existing page, restore the known-answer audio first. The build never starts a model. Run the turns command in the [review guide](../TURN_EVAL.md) to refresh a multi-reply packet.

Only if the extra practice audio needs replacing, run the following with the installed Kokoro model. Rebuild the page afterward.

~~~bash
taskpolicy -c utility env HF_HUB_OFFLINE=1 .venv/bin/python rubric/make_examples.py
~~~
