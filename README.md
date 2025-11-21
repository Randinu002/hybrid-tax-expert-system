# Hybrid Expert Tax Advisor 🤖🇱🇰

A modern, conversational Expert System designed to advise Sri Lankan freelancers on their tax obligations. This project combines the reasoning power of a **Large Language Model (LLM)** with the logical precision of a **Rule-Based Inference Engine**.

### 🛠️ Powered By

* **🐍 Python** – The Core Logic
* **🔴 Streamlit** – The User Interface
* **✨ Google Gemini** – The Explanation Engine
* **⚖️ Experta** – The Rule-Based Inference Engine

---

## 📖 Table of Contents
1. [What is an Expert System?](#-what-is-an-expert-system)
2. [The Problem](#-the-problem)
3. [The Solution: Hybrid Architecture](#-the-solution-hybrid-architecture)
4. [Key Features](#-key-features)
5. [Installation & Setup](#-installation--setup)
6. [How to Run](#-how-to-run)

---

## 🧠 What is an Expert System?

An **Expert System (ES)** is a branch of Artificial Intelligence that emulates the decision-making ability of a human expert. Unlike standard procedural code, an expert system separates knowledge from the reasoning mechanism.

Traditionally, Expert Systems consist of:
1.  **Knowledge Base:** Facts and rules (heuristics) about a specific domain.
2.  **Inference Engine:** The logic that applies rules to known facts to deduce new information.
3.  **User Interface:** How the user interacts with the system.
4.  **Explanation Facility:** The ability to explain *why* a conclusion was reached.

This project represents a **Modern Hybrid Expert System**, replacing the traditional static UI with a conversational LLM while keeping the rigorous logic of a rule engine.

---

## 🚩 The Problem

The tax landscape for individual freelancers ("Service Exporters") in Sri Lanka is complex and frequently changing.
* **Confusion:** Freelancers often struggle to determine if they qualify for the concessionary **15% tax rate** or the standard **progressive rates (up to 36%)**.
* **Regulatory Thresholds:** Many are unaware of the **LKR 60 Million** threshold for VAT registration.
* **Access:** Professional chartered accountants are not always accessible for quick, initial consultations ("triage").

---

## 💡 The Solution: Hybrid Architecture

This system solves the problem by combining two powerful technologies:

1.  **Conversational Engine (Google Gemini LLM):**
    * Acts as the **User Interface** and **Explanation Facility**.
    * Conducts a guided interview to gather facts.
    * Parses natural language (e.g., "I have about 30k insurance") into structured data.
    * Generates dynamic, human-friendly explanations for every rule that fires.

2.  **Logical Engine (`experta` Shell):**
    * Acts as the **Inference Engine** and **Knowledge Base**.
    * Contains the hard-coded, legal tax rules (heuristics).
    * Performs deterministic calculations to ensure financial accuracy (preventing LLM hallucinations).

---

## ✨ Key Features

This system demonstrates the core characteristics of a true Expert System:
* **Narrow Domain:** Specialized exclusively for Individual Freelancers (not corporate or PAYE).
* **Heuristic Reasoning:** Uses "Rules of Thumb" derived from tax law (e.g., *IF income > 1.8M AND remitted THEN rate = 15%*).
* **Uncertainty Handling:** The system can parse vague user inputs and extract valid facts.
* **Hybrid Tools:** Integrated with a live API to convert foreign currency (USD, EUR, etc.) to LKR in real-time.
* **Explainability:** It doesn't just give an answer; it explains the *rule* behind the answer using the user's specific data.

---

## ⚙️ Installation & Setup

Follow these steps to run the project on your local machine.

### 1. Clone the Repository
```bash
git clone [https://github.com/Randinu002/hybrid-tax-expert-system.git](https://github.com/Randinu002/hybrid-tax-expert-system.git)
cd hybrid-tax-expert-system