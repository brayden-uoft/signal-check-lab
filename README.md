# Signal Check

[Open the live demo](https://brayden-uoft.github.io/signal-check-lab/)

Try the PCB example. Send **100 mm**, then **εeff = 3.6**, then **actually 20 cm**. One-way delay changes from 0.63289 ns to 1.2658 ns. Use Clear chat before changing designs.

## Public chat v2

The public page downloads router.js and runs a neural network on new text locally. Try “How much current flows through a 220 ohm resistor with 5V across it?” or “Why do we use decoupling capacitors?”

route.py generates 3,879 labeled inputs, normalizes numbers and trains a 5,512-feature character n-gram network with a 64-unit ReLU layer, 19 topic logits and four action logits. inference.js evaluates its exported rounded weights. A softmax action score shows model preference and can be confidently wrong. It is not calibrated answer correctness.

app.js handles safety and vocabulary checks, selects written explanations by predicted topic and turns calculation requests into ASK or DERIVE based on available inputs. Numeric follow-ups inherit the previous calculation. Nine formulas cover PCB delay, DC voltage, power, resistance and current, period, frequency, RC time constant and low-pass cutoff. RETRIEVE requests a source without fetching it. This is a bounded neural classifier with tools, not a generative model. It can miss constraints and misinterpret ambiguous words. Use a single question with positive decimal values and units.

### Open-ended checks

Run the following from the repo after installing requirements. Training regenerates router.js. Tests require Edge.

    python route.py
    python -X utf8 challenge.py https://brayden-uoft.github.io/signal-check-lab/

On 25 hand-written single-turn checks of the full chat, 22 matched the expected action and output fragment. KNOW 4/5, ASK 5/5, DERIVE 5/5, RETRIEVE 5/5, ABSTAIN 3/5. It abstained on a verbose PWM question and asked for irrelevant inputs on clock jitter and political power. This is a small developer check with vocabulary overlap, not an estimate of general accuracy.

### Separate Pythia correctness experiment v2

    python hybrid.py

This regenerates hybrid.json. Pass a local model directory as an optional argument. Same training and calibration sets as v1, new test seed 6975 and two new prompt prefixes. All five variants below share the same 300 test questions. Pythia answered 155 correctly.

| Estimator | Brier | ECE |
|---|---:|---:|
| Numeric only | 0.0269 | 0.0317 |
| Hybrid | 0.0372 | 0.0339 |
| Train mean | 0.2505 | 0.0279 |
| Hidden only | 0.2515 | 0.0330 |
| Token | 0.2979 | 0.2203 |

The new logistic probe uses L-BFGS, L2 regularization and calibration-set temperature selection. For each topic the numeric block contains an intercept and log magnitudes of prompt operands and threshold, signed by comparison direction and Pythia’s predicted class. These come from generator inputs, without computed answers or truth labels. Hybrid adds standardized hidden features scaled by 0.02. Because the formulas become linear in log space, a fitted verifier can learn the comparisons directly. This explains why the numeric model wins. Hidden states alone still fail to beat a constant. The hybrid reaches 96% accuracy among the half ranked most confident. No general language understanding or improved backbone accuracy follows from this. The public trial panel runs hybrid inference on exported features. The optional local Pythia button still uses the original hidden-only head for arbitrary Yes/No text.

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

train.py replaces lab.json for the optional local button. The public trial tests use hybrid.json. Restart the server afterwards. Tests require installed Microsoft Edge and compare against the matching local lab.json. Seeds are fixed, upstream main and hardware differences can affect results.

## Historical v1 experiment (train.py and lab.json)

Generate voltage, DC power, uniform line delay and clock period questions with randomized above/below thresholds. Synthetic values exercise arithmetic, not realistic component distributions. Split by question prefix (800 train, 200 calibration, 300 test), sharing formula families and sentence bodies. Period has a redundant random variable. This measures limited phrasing transfer.

Restrict the final logits to the single tokens " Yes" and " No". Compare argmax with formula truth. Fit 128 weights and one bias to that binary correctness target with regularized BCE and Adam using training-only feature normalization. Choose temperature by minimum calibration Brier loss. Backbone weights remain unchanged.

| Estimate | Test Brier | 10-bin ECE |
|---|---:|---:|
| Training accuracy | 0.2509 | 0.0446 |
| Hidden head | 0.2522 | 0.0612 |
| Conditional token confidence | 0.2858 | 0.1837 |

Lower is better. Brier is mean squared probability error. ECE weights absolute bin gaps by sample fraction. Pythia got 160/300 right. Keeping only the highest head quartile gave 48% accuracy versus 53.3% overall. Scores cluster near chance. There is no demonstrated advantage over a constant or evidence for reliable selective answering. No threshold is used to gate chat. New free-form scores are exploratory.

Semantic clustering of generated explanations, supervised abstention fine-tuning and preference optimization were not run. Binary token entropy ranks these forced choices identically to token confidence when lower entropy means more confident. A useful next experiment would hold out whole formula families and evaluate an independently trained action policy.
