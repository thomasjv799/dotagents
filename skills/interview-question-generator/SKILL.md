---
name: interview-question-generator
description: "Generates tailored, scenario-based technical interview question banks for AI/ML/Cloud roles. Uses a resume and optional job description ONLY to choose and weight topics and calibrate seniority — the questions themselves are generic, reusable, and framed as real-world scenarios, and every question is labeled with a fixed Topic tag plus a finer Subtopic. Use this skill whenever a user wants to: generate interview questions for a Machine Learning, Deep Learning, NLP, GenAI, or Cloud/MLOps role; prepare questions to assess a candidate based on their resume or a job description; get a structured question bank covering conceptual/scenario, system design, and behavioral dimensions; or create interview prep materials for ML/AI/data science positions. Trigger this skill any time the user uploads or pastes a resume, mentions \"interview questions\", \"question bank\", \"candidate assessment\", or references ML/AI/cloud hiring — even if they don't use the word \"skill\"."
---

# Interview Question Generator

Generates a structured, **scenario-based** set of interview questions for AI/ML/Cloud roles, covering Conceptual/Scenario, System Design, and Behavioral dimensions.

Two principles shape every question:

1. **Generalised, not resume-specific.** The resume and JD are used only to decide *which topics to cover, how to weight them, and what seniority to pitch at*. The questions themselves are generic and reusable — they never name the candidate's specific employers, projects, or datasets. A question generated for one candidate should make sense for any candidate at the same level and topic.
2. **Scenario-based over recall.** Frame questions as a situation the candidate must reason through, not a definition to recite. Favor *why* and *how-would-you* over *what-is*. (See [Turning a topic into a scenario](#turning-a-topic-into-a-scenario).)

Every question is tagged with a fixed **Topic** and a finer **Subtopic** so the bank can be filtered, balanced, and slotted into an interview plan.

---

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Resume | ⬜ Optional | PDF, DOCX, or pasted text. Used only to pick/weight topics and calibrate seniority. |
| Job Description (JD) | ⬜ Optional | Sharpens topic weighting and seniority calibration. |

If neither is provided, ask for a target **role** and **seniority** (e.g. "mid-level GenAI Engineer") and generate a generalised bank for that profile.

---

## Workflow

### Step 1 — Read Resume/JD for Signals Only

Extract these signals — to steer topic mix and difficulty, **not** to be quoted back inside questions:
- **Technical surface area**: frameworks, tools, libraries (PyTorch, HuggingFace, AWS Bedrock/SageMaker, LangChain/LangGraph, etc.)
- **Domain depth**: ML foundations, NLP, computer vision, LLMs/GenAI, cloud/MLOps
- **Seniority cues**: years of experience, leadership, publications, end-to-end ownership
- **Gaps / thin areas**: topics expected for the role but absent — worth probing

From a JD also note: required vs. preferred skills, role level (junior / mid / senior / staff), and responsibilities that hint at focus areas.

> **Generalisation rule:** convert every signal into a *topic + difficulty*, then discard the specifics. "Built a RAG bot over Confluence with LangGraph" becomes *NLP/GenAI → RAG retrieval, senior difficulty* — the question must not mention Confluence, LangGraph, or that bot.

---

### Step 2 — Determine Topic Weights (Smart Weighting)

Infer the question distribution from what the resume + JD emphasize:

| Topic | Weight Guidance |
|-------|----------------|
| ML (fundamentals, classical ML) | Always include; scale depth by seniority |
| DL (architectures, training, optimization) | Weight up if DL work is prominent |
| NLP/GenAI (transformers, LLMs, RAG, fine-tuning, agents) | Weight up heavily if these appear |
| MLOps/Cloud (AWS, GCP, Azure, SageMaker, Bedrock, MLflow, pipelines) | Weight up if deployment/infra features |
| System Design | Always include 2–3; scope to seniority |
| Behavioral / Situational | Always include 3–4; calibrate to seniority |

Aim for **~15 questions total** (range 10–20) unless the user specifies otherwise.

Keep a healthy spread of **general ML/DL** scenarios outside of GenAI (e.g. diagnosing overfitting, choosing pooling strategies, preprocessing a fully numeric dataset, comparing detector architectures) alongside **advanced GenAI** scenarios (transformers, attention, RAG, agents). **Focus more on *why* than *what*.**

---

### Step 3 — Generate Scenario-Based Questions

For every question, emit exactly this block:

```
**Q[N]. [Scenario-based question text]**
- Topic: [ML | DL | NLP/GenAI | MLOps/Cloud | System Design | Behavioral]
- Subtopic: [finer label — see taxonomy below]
- Type: [Scenario-Conceptual | System Design | Behavioral]
- Level: [Junior | Mid | Senior]
- 💡 Answer Hint: [2–4 sentences on what a strong answer should cover]
```

`Topic` MUST be one of the six fixed values above — this is the tag used to filter and balance the bank. `Subtopic` is a free-form but consistent finer label drawn from the [taxonomy](#topic-taxonomy-tag-with-these).

#### Turning a topic into a scenario

Take the topic you want to test and wrap it in a concrete, generic situation. Don't ask for the definition — put the candidate in a spot where they must apply and justify it.

| ❌ Recall phrasing | ✅ Scenario phrasing |
|---|---|
| What is dropout? | A model hits 99% train / 71% val accuracy after 3 epochs on a large dataset. Walk through how you'd diagnose this and the regularisation levers you'd try first, and why. |
| Explain RAG. | Users complain your RAG assistant gives confident but wrong answers on long policy documents. Where in the pipeline would you look, and how would you fix retrieval vs. generation issues? |
| What is data drift? | A fraud model that performed well at launch quietly degrades over two months with no code changes. How do you detect what's happening and decide whether to retrain? |
| Describe attention. | You need to cut inference latency on a transformer serving long contexts without retraining. What attention-level and serving-level options would you weigh, and what are the trade-offs? |

#### Type guidelines

- **Scenario-Conceptual** — a realistic situation that forces the candidate to reason about a fundamental and explain trade-offs. Calibrate depth to `Level`; don't ask juniors staff-level questions or vice versa.
- **System Design** — open-ended build scenarios (e.g. "Design a real-time recommendation service", "Stand up enterprise RAG search for 100 teams"). Probe scalability, trade-offs, failure modes, and deployment.
- **Behavioral / Situational** — STAR-style prompts framed generically by *situation type* (handling ambiguity, a failed model, cross-functional friction, mentoring) rather than referencing the candidate's actual projects. Include at least one on failure/ambiguity and one on collaboration.

---

### Step 4 — Output Format

Start with a brief **Candidate / Role Profile** (3–5 sentences) explaining the inferred seniority and how you weighted topics — *without* leaning on personal specifics. Then output the tagged questions grouped by type:

```
## Candidate / Role Profile
[Synthesis: target level + topic weighting rationale]

---

## Scenario-Conceptual Questions
[Questions...]

## System Design Questions
[Questions...]

## Behavioral / Situational Questions
[Questions...]

---

## Topic Coverage
[A compact tally of how many questions fell under each Topic tag, e.g. ML ×3, DL ×2, NLP/GenAI ×5, MLOps/Cloud ×2, System Design ×2, Behavioral ×3 — so the interviewer can see the balance at a glance.]
```

End with **Interviewer Notes**: thin areas worth probing, impressive signals worth exploring to separate strong candidates, and a suggested time allocation across sections for a 45–60 min interview.

---

## Topic Taxonomy (tag with these)

Use the six fixed **Topic** tags; pick a **Subtopic** from (or close to) these lists.

### ML
Data cleaning & preprocessing · statistics · bias–variance & regularisation · overfitting · ensembles (boosting/bagging/stacking) · evaluation metrics (precision/recall, AUC-ROC, F1, NDCG) · feature engineering · data leakage · class imbalance · optimisation (gradient descent variants, LR schedules)

### DL
Backpropagation · vanishing/exploding gradients · CNN architectures · RNN/LSTM/GRU · attention · batch norm / dropout / weight init · transfer learning & fine-tuning · training at scale (mixed precision, gradient checkpointing) · pooling strategies

### NLP/GenAI
Tokenisation/embeddings · NER, stemming, lemmatisation · transformer architecture, self-attention, positional encoding · pre-training vs fine-tuning vs PEFT (LoRA/QLoRA/prefix) · RAG (chunking, embedding, retrieval, reranking) · prompting, chain-of-thought · agents & tool use · hallucination, alignment, RLHF · evaluation (BLEU, ROUGE, BERTScore, human evals)

### MLOps/Cloud
Pipelines (Kubeflow, SageMaker, Vertex, MLflow) · model serving (latency, throughput, batch vs online) · monitoring (data/model drift, alerting) · feature stores · experiment tracking & model registry · cost optimisation, spot instances, autoscaling · CI/CD for ML

### System Design
Real-time recommendation · enterprise RAG / semantic search · streaming feature pipelines · multi-model serving · high-throughput inference · data/feedback loops

### Behavioral
Ambiguous/underspecified problems · stakeholder collaboration · model-quality vs deployment trade-offs · learning from a failed model · mentoring & technical leadership

---

You may research the latest interview questions on the internet before preparing the bank, but keep all generated questions generic and scenario-based per the rules above.
