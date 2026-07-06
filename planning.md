Provenance Guard is a backend system that a creative sharing platform could use to classify user submitted content, score confidence in that classification, surface a transparency label to users, and handle appeals from creators who believed they have been misclassified.

## Path that single piece of text takes from submission to the label a user sees:
User submits text to POST /submit --> Rate limiter checks if they're allowed --> Detection Pipeline runs Signal 1 + Signal 2 --> Score combines into one confidence score --> Confidence score maps to a transparency label --> Result + label returned to user --> Everything gets written to the audit log --> User can disagree if they believe that their content has been misclassified through POST /appeal --> Appeal + original decision both logged --> Status changed to "under review"

## Detection Signals: 
The two detection signals that are mentioned in the architecture narrative are perplexity and sylistic fingerprinting. Perplexity measures how predictable the text is to a language model, which is done by running the submitted text through a language model and measuring how surprised the model is by each next word. A large language model would often return the score for perplexity as a raw number (unbounded positive float), which can range from a small value to an incredibly large value. To use this number, you would need to normalize the value so that it falls into a 0-1 range. A score closer to 1 denotes lower perplexity while a score closer to 0 denotes a higher perplexity. In this case, a higher perplexity means that the inputted text appears human-like (closer to 0).

Sylistic fingerprinting refers to how unique the writing style is. It takes into account the sentence length variance, punctuation choices, paragraph structure, vocabulary diversity, and many other factors to determine how unique the provided text is. This detection signal is a culmination of multiple different sub-metrics, each normalized to 0-1. 

These two detection signals will be combined together into one confidence score. The formula for this combined score would be confidence_score = (perplexity score * 0.5) + (stylistic score * 0.5). A score that is borderline, such as 0.6, means that it leans more towards being AI generated. The confidence score is a continuous value that ranges from 0 to 1, where 0 is confidently human-written and 1 is confidently AI-generated. 

## Appeals:
The original content creator/submitter has the right to submit an appeal based on the misclassification of their artwork. The creator would need to submit the submission ID and a reasoning for the appeal. When the creator has submitted their appeal, the information provided from the creator is written into a new appeal record as well as the timestamp, original confidence score, original label, and the reasoning. A human would see the list of appeals, each showing the submission text, original signal scores, original confidence score, and a way to mark the appeal as either upheld or overturned. 

## False Positives: 
In this detection system, there is a real possibility that it recognizes human content as artificially generated. It will provide us with a confidence score that will reflect how certain it is. The creator will be able to appeal by prompting the system that it was misclassified. 

## Anticipated Edge Cases:
Based on the signals, there are some potential edge cases.
Case 1: Simple, repetitive poetry such as a nursery rhyme would score low on vocabulary density and would be flagged as "AI-like" by the classification program.
Case 2: Non-native English speakers writing formally would also show low burstiness and low perplexity as they follow the strict grammar rules and avoid idioms to reduce error risk. 

## API Sketch: 
POST /submit: accepts text --> returns {result, confidence score, label text} 
POST /appeal: accepts submission ID + reasoning --> returns updated "under review" status
GET /log: returns audit entries (decisions, signals used, score, appeals)

## Diagram:
1. Submission flow: Raw text --> signal scores --> combined score --> label text --> log entry --> sent to user
2. Appeal flow: log and label sent to user --> POST /appeal --> appeal decision and original decision logged in entry --> status changed to "under review" --> need human revision to confirm appeal

## Architecture

SUBMISSION FLOW:

  User Entry 
   |
   | Raw Text
   v
POST /submit --> Rate Limiter --(if allowed)--> Detection Pipeline
                         |                                  |
                    (if blocked)                    +-------+-------+
                         |                          |               |
                         v                    Signal 1:        Signal 2:
                  429 response              Perplexity      Stylistic
                                                   |          Fingerprint
                                                   |               |
                                             score (0-1)     score (0-1)
                                                   +-------+-------+
                                                           |
                                                           v
                                              Combine into confidence_score
                                                           |
                                                           v
                                              Map score --> label text
                                                    (Likely Human /
                                                     Uncertain /
                                                     Likely AI)
                                                           |
                                    +----------------------+----------------------+
                                    |                                             |
                                    v                                             v
                          Write entry to Audit Log              Return {result, confidence_score,
                                                                     label_text} to user


APPEAL FLOW:

  User (disagrees with label)
   |
   | submission_id + reasoning
   v
POST /appeal --> Create appeal record --> Update submission status
                                                   to "under review"
                            |                              |
                            v                              v
                  Log appeal alongside          Return updated status
                   original decision in                to user
                   Audit Log

The submitted text is passed through rate limiter then it runs through the two detection signals, each scoring it between a 0-1 range. The two scores are combined into one confidence value, which is mapped to the labels and returned to the user. If the user appeals the result, then their reasoning is logged in an appeal. The submission's status changes to under review, and the user is prompted with the status. 


## AI Tool Plan

### M3 (Submission endpoint + first signal)
- Sections provided to AI tool: Detection Signals (Signal 1: Perplexity), API Sketch (POST /submit),
  Architecture diagram (submission flow)
- What I'll ask for: A Flask app skeleton with a POST /submit route, plus a standalone function
  implementing the perplexity signal that accepts raw text and returns a normalized 0-1 float
- Verification: Run the perplexity function directly against 2-3 known-human and 2-3 known-AI
  text samples before wiring it into the endpoint, confirming scores trend in the expected
  direction (lower for human, higher for AI)

### M4 (Second signal + confidence scoring)
- Sections provided to AI tool: Detection Signals (Signal 2: Stylistic Fingerprinting),
  Uncertainty Representation (thresholds + combination formula), Architecture diagram
- What I'll ask for: A stylistic fingerprinting function (sentence variance, vocabulary
  diversity, punctuation scoring) returning a normalized 0-1 float, plus the score-combination
  logic that merges both signals into one confidence_score
- Verification: Test the combination formula with hand-picked input pairs (e.g., both signals
  agree high, both agree low, signals disagree) and confirm the combined score responds
  sensibly — especially that disagreement pulls the score toward the uncertain band rather
  than averaging into a falsely confident result

### M5 (Production layer)
- Sections provided to AI tool: Transparency Label Design (three label variants), Appeals
  Workflow, Architecture diagram (appeal flow)
- What I'll ask for: Label-generation logic that maps confidence_score to the correct label
  text, plus the POST /appeal endpoint (accepts submission_id + reasoning, updates status,
  writes to audit log)
- Verification: Submit test inputs that land in each of the three threshold bands and confirm
  all three label variants are reachable and worded correctly; submit a test appeal and confirm
  status changes to "under review" and both the original decision and appeal appear together
  in GET /log