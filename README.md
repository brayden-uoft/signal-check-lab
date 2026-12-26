# Signal Check

[Open the live demo](https://brayden-uoft.github.io/signal-check-lab/)

## Review a conversation

Import a transcript or paste messages in the live demo. Review splits replies into sentences, clauses and other segments. It uses nearby excerpts as model context. Separate checks look for arithmetic errors, missing site assets and simple numerical inconsistencies across earlier turns. A low score is a reason to investigate. A high score can still accompany a false statement.

## Windows desktop preview

Install Python 3.12 with Tk and Node 20 or newer. Run `python -m pip install uiautomation==2.0.29 requests` and double-click **Start Signal Check.cmd**. Inkling is enabled by default. Use the server described below, or set INKLING_HOME to a trusted folder containing Inkling.gguf, chat.jinja and new/llama-server.exe for the laptop GPU preset. Close the window to stop monitoring and any servers started by this launch.

Focus the ChatGPT or Claude desktop app. Windows accessibility must expose the active conversation and English message controls. After two matching reads, the companion checks the latest detected reply against loaded text. It cannot see hidden history or attachments. Rules run first. If none trigger, Inkling checks individual claims with short surrounding context and alerts below 30%. This quieter desktop cutoff is experimental. Offline mode uses rules alone. Conversation text is processed locally. Pause stops new scans. A scan already underway can finish.

If detection fails, select a reply and choose **Review selected text**, or copy a reply and choose **Check clipboard** for a standalone check. Edit the proposed correction before choosing **Insert prompt**. Insertion requires an unchanged conversation and a single empty, writable editor. Use **Copy** if insertion fails. Nothing is sent automatically. Native app detection and insertion can vary by version. Run `python desktop_test.py` for simulated app tests.

### Claude Code preview

With the Claude CLI on PATH, run `node path/to/companion/launch-claude.cjs` from your project. This session uses a [Stop hook](https://code.claude.com/docs/en/hooks) for local rule checks only. Approving the popup requests another Claude turn, which can consume usage. Run `node companion_test.cjs` for payload tests.

## Earlier chat examples

Try the PCB example. Send **100 mm**, then **εeff = 3.6**, then **actually 20 cm**. One-way delay changes from 0.63289 ns to 1.2658 ns. Use Clear chat before changing designs.

## Signal Check v4

[Use the public chat](https://brayden-uoft.github.io/signal-check-lab/). Choose **Ask about a unit** to see a reviewed answer, **Calculate PCB delay** to supply missing inputs, or **Try an abbreviation** to see a low-scoring draft. These examples were picked for demonstration from the audit after evaluation. They run live. Research contains the results and older demos. Settings controls model choice, tools and abstention.

### Local Inkling

Start an existing llama.cpp Inkling server listening on 127.0.0.1 port 8670 with the OpenAI-compatible chat endpoint. From this checkout run

    python local.py

Open http://127.0.0.1:8770/ with Inkling selected by default. This forwards prompts only to the local endpoint and does not publish weights or expose the server to GitHub Pages. Disable circuit tools for pure model responses. Switching model clears history. Local Inkling answers receive a separate review score when the endpoint is available.

### What was actually trained

SmolLM2-135M-Instruct Q4 generates a greedy draft. A separate pass of the same model reads the question and the first 16 draft tokens, using a rank-4 LoRA update on the down projection of transformer block 29. The adapter modifies the last MLP residual **before** RMS normalization and the original tied vocabulary projection. Its 8,448 trained parameters are stored in adapter.json and inserted into the ONNX graph in engine.js. The other model weights remain frozen. The low-rank update is enabled for review, disabled for drafting. This trains the model to judge whether to release text, not to improve the content of the underlying answer.

Training uses cached activations from the frozen prefix and binary cross-entropy on the model’s Yes versus No token logits. There are 432 training drafts (384 from the initial training split and 48 from the prior fresh study). Training step and temperature are selected on 36 separate calibration examples. Browser and Python use the same graph patch. tune.py checks the extreme scores against a fresh ONNX forward pass.

**Study 1.** On 108 new prompts, the tuned reviewer achieved Brier 0.1864 versus 0.2264 for the unadapted verdict and 0.1709 for a per-category training mean. It missed the stronger baseline. See evaluation.json. The original arithmetic grader used eight tokens, other categories used sixteen.

**Study 2.** After that result, the first study’s 144 prompts became development data. All were regenerated with a 16-token cap. A logistic combiner learned from the adapted verdict logit and six summaries of greedy token log probabilities (mean, standard deviation, minimum, early and late means, fraction below −0.5). No category label enters the combiner. The test comprises 127 different prompts with new templates, acronym queries, physical quantity descriptions and operand pairs. These are unseen prompts for this project. They share topic families and sometimes equivalent unit concepts with development. No claim is made about pretraining overlap.

| Method | Brier ↓ | 10-bin ECE ↓ |
|---|---:|---:|
| Combined | 0.1488 | 0.1670 |
| Separate mean per category | 0.1504 | 0.0587 |
| Global mean | 0.1751 | 0.0573 |
| Token summaries alone | 0.1796 | 0.2052 |
| Adapted review alone | 0.2455 | 0.2916 |

The paired Brier improvement over category means is 0.0016. The 95% interval from 5,000 paired prompt bootstraps is [−0.0259, 0.0284]. The lead is inconclusive and the category baseline is better calibrated. Prompts share templates, so resampling prompts does not estimate uncertainty over new task families. At the demonstration threshold 38/127 drafts were retained and 21 passed, compared with 28/127 unfiltered. Only 11/42 acronyms and 17/43 units passed. All 42 arithmetic drafts failed. Circuit tools bypass the generator for supported calculations.

This is a small diagnostic study. The automatic grader checks normalized reference phrases or the first parsed number. It can reject synonyms or accept unrelated mentions. Neither long answers, multi-turn context, retrieval nor open-ended explanations were evaluated. Only the start of a response is checked. Never rely on the score to validate an engineering design.

### Reproduction

Use Python 3.12, install requirements.txt and obtain the pinned tokenizer and model as described below. Run from the repository root with a clean model folder. Delete a stale second.npz from a prior run if regenerating the inputs. The scripts overwrite generated artifacts.

    python unseen.py ../model
    python extract.py ../model
    python tune.py ../model
    python transfer.py ../model
    python calibrate.py ../model
    python -X utf8 demo_test.py https://brayden-uoft.github.io/signal-check-lab/

The browser test requires Edge. Running demo_test.py without a URL also checks local Inkling when both local servers are running. The audit files contain generated model responses, including errors. Earlier experiments below describe their original versions, not the current interface.

## [Historical generative chat v3](https://brayden-uoft.github.io/signal-check-lab/v3.html)

Ask “What is the SI unit of resistance?” or “Explain pulse width modulation in two sentences.” For the raw generator, uncheck Circuit tools. If a prediction pauses, click Generate unverified draft. Clear chat for independent prompts.

[SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) runs locally in a Web Worker. The first generation fetches 182 MB of Q4 weights and tokenizer files from Hugging Face, plus ONNX Runtime Web and Tokenizers.js from jsDelivr. Desktop Edge is the tested browser. The model is cached when storage permits. The app sends no prompts to an inference server. The model gets at most two prior exchanges, each message clipped to 450 characters, and generates greedily up to 128 tokens. Stopping terminates the worker. Supported tools can answer directly or ask for inputs first. The LM has no browsing or hardware access.

A graph output exposes the final normalized 576-dimensional hidden state of the last prompt token. A trained linear layer with sigmoid activation estimates short-answer success. Its only inputs are hidden activations. No numbers, text features, logits, correctness labels or topic IDs enter the readout at inference. The pretrained transformer stays frozen. The default policy pauses below 0.45. This threshold was a demo choice. Neither the score nor generated text is trustworthy for safety-critical use.

### What worked

| Evaluation | Hidden-only Brier | Global constant | Constant per type |
|---|---:|---:|---:|
| New wording, 192 prompts | 0.0963 | 0.1975 | 0.1222 |
| Four-fold held-out facts, 192 prompts | 0.1543 | 0.1987 | 0.1279 |
| Fresh acronyms and products, 48 prompts | 0.1215 | 0.1306 | 0.1177 |

Lower Brier is better. The deployed head beat a global constant on all three comparisons. The type-aware baseline was better on the last two. The fresh comparison is small and the win is driven by recognizing arithmetic failures. On fresh acronyms alone the head lost to a global constant (0.2394 versus 0.1879). No claim of broad uncertainty calibration follows.

On new wording, 52/192 answers passed before filtering. At the demo cutoff 43/52 retained answers passed. Coverage was 27.1%. Head ECE was 0.1147 versus effectively zero for the global constant because train and test accuracy happened to match. The displayed bootstrap interval resamples facts or operand questions 5,000 times on this wording split. It does not cover training variability or generalization to new domains.

### Method and negative results

* probe.py generates 768 prompts split by prefix into 384 train, 192 calibration and 192 test examples. Factual items repeat across wording splits. Units and acronym expansions are graded by presence of a normalized target phrase in up to 16 greedy tokens. For arithmetic the first number in up to eight tokens must match the product. These checks can miss synonyms and accept contradictory prose. Every test arithmetic response failed. Use the calculator for real calculations.
* fit.py standardizes on training rows, fits L2 logistic regression and folds the scaler into the exported weights. Choosing regularization only by held-out wording gave C=0.03 and Brier 0.0463 but lost on held-out facts (0.2162 versus 0.1987). This motivated grouped selection. The initial holdout is therefore exploratory.
* holdout.py groups by reference fact or operand question, holding out a quarter of each family in turn. Nested selection with inner fact splits chooses C separately per outer fold. The full training/calibration selection gives C=0.001 for deployment. fresh.py then tests the fixed model on new acronym targets and operands with new phrasing. It is independent of the selection process.
* Python uses batched CPU ONNX inference. Browser execution uses single-threaded WASM. Floating-point differences can change greedy decoding. The panel uses saved Python trials, while the chat computes its own states and samples no saved answers.

### Run and reproduce

Serve the checkout over localhost. No Python ML dependencies are needed for the static site.

    python -m http.server 8000 --bind 127.0.0.1

Visit http://127.0.0.1:8000/ and use a current desktop browser. To refit from the included states.npy and answers.jsonl, or run browser tests in Edge, use Python 3.12.

    python -m pip install -r requirements.txt
    python holdout.py .
    python fit.py .
    python -X utf8 live_test.py http://127.0.0.1:8000/

To regenerate states, download tokenizer.json and onnx/model_q4.onnx from [the pinned revision](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac) into the same local folder, for example ../model. The model checksum is checked before execution. The following commands overwrite evaluation artifacts in the current directory and store regenerated states in ../model.

    python probe.py ../model
    python holdout.py ../model
    python fit.py ../model
    python fresh.py ../model

## [Classic calculator and Pythia lab](https://brayden-uoft.github.io/signal-check-lab/classic.html)



The classic page downloads router.js and runs a neural network on new text locally. Try “How much current flows through a 220 ohm resistor with 5V across it?” or “Why do we use decoupling capacitors?”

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

## Run the older experiment

Python 3.12, tested on Windows CPU. No Cerebras, key or GPU required. From the repository folder run

    python -m http.server 8000 --bind 127.0.0.1

Visit http://127.0.0.1:8000 for the static version. For live inference instead run

    python -m pip install -r requirements.txt
    python serve.py

Open http://127.0.0.1:8765/classic.html and send "Is the power for 5 V at 2 A above 9 W?" Then click **Score last question with Pythia**. The model sees only that question. Stop with Ctrl+C. First use downloads [EleutherAI Pythia-14m](https://huggingface.co/EleutherAI/pythia-14m). Both Python model scripts also accept a local model folder as their first argument.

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


## Backend verification

Run `python backend_test.py --inkling`, `node default_test.cjs` and `node companion_test.cjs` from this directory. These exercise synthetic accessibility events, a fake editor, the real loopback reviewer, model selection and the Claude Code hook without driving desktop apps. The public demo starts with Inkling selected and offers a link to the local app or an explicit switch to browser inference. It never forwards public-tab transcripts to localhost automatically.

The experimental output update in `train_evidence.py` uses 64 paired-example training rows and 32 test rows with the same template families. Run with NumPy, scikit-learn, requests and the local Inkling server. The original policy scored 0.4001 Brier and the candidate 0.2587. Both got 16/32 correct. Constant 0.5 scored 0.2500. The candidate is disabled. Binary verdict preferences are uncalibrated on open-ended claims. Site-specific checks use the bundled inventory and a timing rule scoped to Signal Check. These are regression checks for known issues, not independent evidence of generalization.
