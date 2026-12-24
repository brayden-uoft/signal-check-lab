# Signal Check

[Open the live demo](https://brayden-uoft.github.io/signal-check-lab/)

Try the PCB example. Send **100 mm**, then **εeff = 3.6**, then **actually 20 cm**. One-way delay changes from 0.63289 ns to 1.2658 ns. Use Clear chat before changing designs.

## Two different questions

* Can the assistant act? A browser rule set selects a stored definition, derivation, missing-input request, source request or abstention. It handles positive decimal quantities in the listed units for four formulas. It does not fetch documents. It can misunderstand unfamiliar wording, ignore extra constraints and reuse previous inputs. Check the displayed assumptions. This is a teaching demo.
* Will the language model be correct? A learned logistic head estimates correctness of Pythia's forced Yes/No answer. Pages computes this in JavaScript on saved standardized final hidden states, with no API calls. The local server also runs the frozen backbone on new single-turn questions. Neither estimate measures calculator correctness.

## Run

Python 3.12, tested on Windows CPU. No Cerebras, key or GPU required. From the repository folder run

    python -m http.server 8000 --bind 127.0.0.1

Visit http://127.0.0.1:8000 for the static version. For live inference instead run

    python -m pip install -r requirements.txt
    python serve.py

Open http://127.0.0.1:8765 and send "Is the power for 5 V at 2 A above 9 W?" Then click **Score last question with Pythia**. The model sees only that question. Stop with Ctrl+C. First use downloads [EleutherAI Pythia-14m](https://huggingface.co/EleutherAI/pythia-14m). Both Python model scripts also accept a local model folder as their first argument.

## Reproduce

    python train.py
    python test.py http://127.0.0.1:8765/
    python test.py https://brayden-uoft.github.io/signal-check-lab/

Training replaces lab.json. Restart the server afterwards. Tests require installed Microsoft Edge and compare against the matching local lab.json. Seeds are fixed, upstream main and hardware differences can affect results.

## Experiment

Generate voltage, DC power, uniform line delay and clock period questions with randomized above/below thresholds. Synthetic values exercise arithmetic, not realistic component distributions. Split by question prefix (800 train, 200 calibration, 300 test), sharing formula families and sentence bodies. Period has a redundant random variable. This measures limited phrasing transfer.

Restrict the final logits to the single tokens " Yes" and " No". Compare argmax with formula truth. Fit 128 weights and one bias to that binary correctness target with regularized BCE and Adam using training-only feature normalization. Choose temperature by minimum calibration Brier loss. Backbone weights remain unchanged.

| Estimate | Test Brier | 10-bin ECE |
|---|---:|---:|
| Training accuracy | 0.2509 | 0.0446 |
| Hidden head | 0.2522 | 0.0612 |
| Conditional token confidence | 0.2858 | 0.1837 |

Lower is better. Brier is mean squared probability error. ECE weights absolute bin gaps by sample fraction. Pythia got 160/300 right. Keeping only the highest head quartile gave 48% accuracy versus 53.3% overall. Scores cluster near chance. There is no demonstrated advantage over a constant or evidence for reliable selective answering. No threshold is used to gate chat. New free-form scores are exploratory.

Semantic clustering of generated explanations, supervised abstention fine-tuning and preference optimization were not run. Binary token entropy ranks these forced choices identically to token confidence when lower entropy means more confident. A useful next experiment would hold out whole formula families and evaluate an independently trained action policy.
