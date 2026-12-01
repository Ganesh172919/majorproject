<!-- code: EXP | title: Decision Explanation and Reason-Code Standard | version: 2026.1 -->
# Decision Explanation and Reason-Code Standard

This standard sets how the portal explains a screening outcome to a reviewer and to a member.

## 1.1 Principles
An explanation states the outcome, the specific reasons, the evidence behind each reason, and what would change the outcome. It uses plain language, names the policy clause, and separates measured facts from model estimates. It never states or implies that a member committed fraud.

## 1.2 Reviewer explanation
The reviewer explanation lists the calibrated probability and its uncertainty, the conformal prediction set, the expected loss compared with the cost of a review, the strongest TreeSHAP contributions in plain words, every rule that fired with its policy citation, document checks, and known limits of the model.

## 1.3 Member explanation
The member explanation states whether the claim is being processed normally or needs more review, gives each reason code in plain words, lists the documents that would resolve the review, and explains how to respond or appeal.

## 2.1 Reason codes
RC-01 Amount large relative to declared income. RC-02 Pediatric benefit used for an adult member. RC-03 Routine encounter above the routine sub-limit. RC-04 High-cost treatment needs a pre-authorisation reference. RC-05 Emergency charges may belong to one encounter. RC-06 High-value paper claim needs provider confirmation. RC-07 Weekend routine service needs appointment confirmation. RC-08 Claim and bill do not agree. RC-09 The same document appears on another claim. RC-10 The document shows signs of editing. RC-11 Screening model referred the claim for review. RC-12 Evidence was incomplete or the models disagreed.

## 3.1 Limits that must be disclosed
Explanations of model scores describe the model, not the world. In this study the model learned that the workbook labels depend on claim amount and declared income; explanations must say so when those fields dominate.
