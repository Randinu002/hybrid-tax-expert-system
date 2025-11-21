import streamlit as st
import google.generativeai as genai
import requests
import os
import json
from experta import * 

st.sidebar.title("Configuration")
api_key_input = st.sidebar.text_input(
    "Enter your Google API Key", 
    type="password",
    help="Get your key from Google AI Studio. We don't save this."
)

models_configured = False
api_key_to_use = api_key_input

if not api_key_input:
    try:
        api_key_to_use = st.secrets.get("GOOGLE_API_KEY")
    except: 
        pass 

if api_key_to_use:
    try:
        genai.configure(api_key=api_key_to_use)
        
        question_model = genai.GenerativeModel('gemini-2.5-flash') 
        parser_model = genai.GenerativeModel(
            'gemini-2.5-flash', 
            generation_config=genai.GenerationConfig(temperature=0.0)
        )
        models_configured = True
    except Exception as e:
        st.error(f"Error configuring Google AI. Is your API key valid? Error: {e}")
        st.stop()
else:
    st.error("Please enter your Google API Key in the sidebar to start the expert system.")
    st.stop()



@st.cache_data(ttl=3600) 
def get_live_lkr_rate(base_currency="USD"):
    st.toast(f"Calling Currency API for {base_currency}...")
    api_url = f"https://open.er-api.io/v6/latest/{base_currency.upper()}"
    try:
        response = requests.get(api_url, timeout=5)
        response.raise_for_status()
        data = response.json()
        if data.get('result') == 'success' and 'LKR' in data['rates']:
            return data['rates']['LKR']
        else:
            return None
    except Exception as e:
        print(f"--- [Tool Error: API call failed ({e})] ---")
        return None

def generate_dynamic_explanation(rule_name, calculation_details, user_facts):
    prompt = f"""
    You are an expert tax advisor. A tax rule has just been triggered for your client.
    Your task is to explain *why* this rule fired and present the calculation.
    
    Rule that fired: {rule_name}
    Client's relevant facts: {user_facts}
    The calculation result is: {calculation_details}
    
    Generate a simple, clear, two-part response (in Markdown):
    1.  **Result:** (The one-sentence conclusion)
    2.  **Explanation:** (A dynamic, step-by-step explanation)
    """
    response = question_model.generate_content(prompt)
    return f"### {rule_name}\n{response.text}\n***"

def calculate_progressive_tax(profit, deductions):
    relief = 1800000.0
    adjusted_profit = profit - deductions
    taxable_income = max(0.0, adjusted_profit - relief)
    tax_due = 0.0
    
    if taxable_income > 0:
        brackets = [(1200000, 0.06), (1200000, 0.12), (1200000, 0.18), (1200000, 0.24), (1200000, 0.30)]
        remaining_income = taxable_income
        for amount, rate in brackets:
            if remaining_income <= 0: break
            taxable_part = min(remaining_income, amount)
            tax_due += taxable_part * rate
            remaining_income -= taxable_part
        if remaining_income > 0: tax_due += remaining_income * 0.36
    
    return tax_due, f"""
    Total Profit: LKR {profit:,.2f}
    - Qualifying Payments: LKR {deductions:,.2f}
    = Adjusted Profit: LKR {adjusted_profit:,.2f}
    - Personal Relief: LKR {relief:,.2f}
    = Final Taxable Income: LKR {taxable_income:,.2f}
    ---
    **Calculated Tax (Progressive): LKR {tax_due:,.2f}**
    """

def calculate_concessionary_tax(profit, deductions):
    relief = 1800000.0
    adjusted_profit = profit - deductions
    taxable_income = max(0.0, adjusted_profit - relief)
    tax_due = taxable_income * 0.15
    
    return tax_due, f"""
    Total Profit: LKR {profit:,.2f}
    - Qualifying Payments: LKR {deductions:,.2f}
    = Adjusted Profit: LKR {adjusted_profit:,.2f}
    - Personal Relief: LKR {relief:,.2f}
    = Final Taxable Income: LKR {taxable_income:,.2f}
    ---
    **Calculated Tax (at 15%): LKR {tax_due:,.2f}**
    """

class FreelancerProfile(Fact):
    annual_profit_lkr = Field(float, mandatory=True)
    qualifying_payments = Field(float, mandatory=True)
    income_source = Field(str, mandatory=True)
    remitted_to_sl = Field(bool, mandatory=True)
    revenue_lkr = Field(float, mandatory=True)

class TaxAdvisorEngine(KnowledgeEngine):
    
    @Rule(salience=10) 
    def check_tin_registration(self):
        self.report.append(generate_dynamic_explanation(
            rule_name="Advice 1: TIN Registration",
            calculation_details="This is a mandatory requirement for all income earners.",
            user_facts="You have indicated that you are earning income."
        ))

    @Rule(AS.f << FreelancerProfile(
        annual_profit_lkr=W('profit'),
        qualifying_payments=W('payments'),
        income_source=W('source'),
        remitted_to_sl=W('remitted')
    ),
    TEST(lambda profit, payments: (profit - payments) <= 1800000),
    salience=5 
    )
    def advice_low_income(self, f, source, remitted, profit, payments):
        if source == 'foreign' and remitted:
            tax_due, calc_details = calculate_concessionary_tax(profit, payments)
        else:
            tax_due, calc_details = calculate_progressive_tax(profit, payments)
        self.report.append(generate_dynamic_explanation(
            rule_name="Advice 2: Income Tax (No Tax Due)",
            calculation_details=f"Your profit after deductions is below the LKR 1,800,000 tax-free threshold.\n{calc_details}",
            user_facts=f
        ))

    @Rule(AS.f << FreelancerProfile(
        annual_profit_lkr=W('profit'),
        qualifying_payments=W('payments'),
        income_source=L('local') | L('other')
    ),
    TEST(lambda profit, payments: (profit - payments) > 1800000),
    salience=5 
    )
    def advice_local_tax(self, f, profit, payments):
        tax_due, calc_details = calculate_progressive_tax(profit, payments)
        self.report.append(generate_dynamic_explanation(
            rule_name="Advice 3: Income Tax (Local/Progressive Rate)",
            calculation_details=calc_details,
            user_facts=f
        ))

    @Rule(AS.f << FreelancerProfile(
        annual_profit_lkr=W('profit'),
        qualifying_payments=W('payments'),
        income_source='foreign',
        remitted_to_sl=True
    ),
    TEST(lambda profit, payments: (profit - payments) > 1800000),
    salience=5 
    )
    def advice_foreign_remitted(self, f, profit, payments):
        tax_due, calc_details = calculate_concessionary_tax(profit, payments)
        self.report.append(generate_dynamic_explanation(
            rule_name="Advice 4: Income Tax (Foreign, Concessionary Rate)",
            calculation_details=calc_details,
            user_facts=f
        ))

    @Rule(AS.f << FreelancerProfile(
        annual_profit_lkr=W('profit'),
        qualifying_payments=W('payments'),
        income_source='foreign',
        remitted_to_sl=False
    ),
    TEST(lambda profit, payments: (profit - payments) > 1800000),
    salience=5 
    )
    def advice_foreign_not_remitted(self, f, profit, payments):
        tax_due, calc_details = calculate_progressive_tax(profit, payments)
        self.report.append(generate_dynamic_explanation(
            rule_name="Advice 5: Income Tax (Foreign, Not Remitted)",
            calculation_details=f"This income is taxed at the 'Progressive Rate' because it was not remitted.\n{calc_details}",
            user_facts=f
        ))
        
    @Rule(AS.f << FreelancerProfile(revenue_lkr=P(lambda x: x >= 60000000)),
          salience=0) 
    def advice_vat_registration(self, f):
        self.report.append(generate_dynamic_explanation(
            rule_name="Advice 6: VAT Registration (Required)",
            calculation_details=f"Your total revenue of LKR {f['revenue_lkr']:,.2f} is at or above the LKR 60,000,000 threshold.",
            user_facts=f
        ))

    @Rule(AS.f << FreelancerProfile(revenue_lkr=P(lambda x: x < 60000000)),
          salience=0) 
    def advice_no_vat(self, f):
        self.report.append(generate_dynamic_explanation(
            rule_name="Advice 7: VAT Registration (Not Required)",
            calculation_details=f"Your total revenue of LKR {f['revenue_lkr']:,.2f} is below the LKR 60,000,000 threshold.",
            user_facts=f
        ))

if 'stage' not in st.session_state:
    st.session_state.stage = "PHASE_1_GATHERING"
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'working_memory' not in st.session_state:
    st.session_state.working_memory = {
        "income_source": None, "profit_amount": None, "profit_currency": None,
        "annual_profit_lkr": None, "is_remitted": False, "annual_revenue_lkr": None,
        "other_income_lkr": None, "qualifying_payments": None
    }
if 'facts_to_find_list' not in st.session_state:
    st.session_state.facts_to_find_list = [
        "income_source", "profit_amount", "profit_currency", 
        "is_remitted", "annual_revenue_lkr", "other_income_lkr", "qualifying_payments"
    ]
if 'current_question' not in st.session_state:
    st.session_state.current_question = "Hello! I'm your AI tax advisor. To start, what is your main income source? (e.g., local freelancing, foreign freelancing, a job)"

st.set_page_config(page_title="Tax Advisor", layout="centered")
st.title("🤖 Expert Tax Advisor")
st.markdown("This system uses a **Gemini LLM** for conversation and an **`experta` Rule Engine** for logic.")

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

def get_expert_response(user_answer):

    if st.session_state.stage == "PHASE_1_GATHERING":
        
        fact_name = st.session_state.facts_to_find_list[0]

        parser_prompt = f"""
        Given the answer: "{user_answer}", extract the value for '{fact_name}'.
        - 'income_source': return 'local', 'foreign', or 'other'.
        - 'profit_amount', 'annual_revenue_lkr', 'other_income_lkr', 'qualifying_payments': return only the number. If 'no' or 'none', return '0'.
        - 'profit_currency': return the 3-letter code (e.g., 'USD').
        - 'is_remitted': return 'True' or 'False'.
        If unsure, return 'None'. **Respond with the single value only.**
        """
        response = parser_model.generate_content(parser_prompt)
        parsed_value = response.text.strip().replace("'", "").replace('"', '').replace("`", "")

        if parsed_value != 'None':
            try:
                if fact_name in ['profit_amount', 'annual_revenue_lkr', 'other_income_lkr', 'qualifying_payments']:
                    st.session_state.working_memory[fact_name] = float(parsed_value)
                elif fact_name == 'is_remitted':
                    st.session_state.working_memory[fact_name] = (parsed_value == 'True') 
                else:
                    st.session_state.working_memory[fact_name] = parsed_value
                st.chat_message("assistant", avatar="ℹ️").info(f"Fact Updated: `{fact_name} = {st.session_state.working_memory[fact_name]}`")
            except ValueError:
                st.chat_message("assistant", avatar="⚠️").error(f"I couldn't understand that number ('{parsed_value}'). Let's try again.")
                return st.session_state.current_question 
        else:
            st.chat_message("assistant", avatar="⚠️").error(f"I'm sorry, I didn't understand that. Let's try that question again.")
            return st.session_state.current_question 

        st.session_state.facts_to_find_list.pop(0)

        if not st.session_state.facts_to_find_list:
            st.session_state.stage = "PHASE_2_CALCULATING"

        else:
            next_fact_name = st.session_state.facts_to_find_list[0]
            
            if next_fact_name == 'is_remitted' and st.session_state.working_memory.get('income_source') != 'foreign':
                st.session_state.facts_to_find_list.pop(0) 
                st.session_state.working_memory['is_remitted'] = False
                if not st.session_state.facts_to_find_list: 
                     st.session_state.stage = "PHASE_2_CALCULATING"
                else:
                    next_fact_name = st.session_state.facts_to_find_list[0] 
            
            if st.session_state.stage == "PHASE_1_GATHERING":
                question_context = ""
                if next_fact_name == "income_source": question_context = "Ask for the user's main income source. Explain you need to know if it's 'local' freelancing, 'foreign' freelancing, or another type like a 'job' or 'business', as the tax rules are different."
                elif next_fact_name == "profit_amount": question_context = "Ask for the *annual profit* from their *main freelance work*. Explain you need this as the base calculation."
                elif next_fact_name == "profit_currency": question_context = "Ask for the currency of the *freelance profit* they just entered. Explain this is needed for conversion to LKR."
                elif next_fact_name == "is_remitted": question_context = "Ask if their *foreign* income was remitted to Sri Lanka via a bank. Explain this is critical for the 15% concessionary tax rate."
                elif next_fact_name == "annual_revenue_lkr": question_context = "Ask for the *total annual revenue* (total sales from *all* sources) in LKR. Explain this is to check against the LKR 60M VAT registration threshold."
                elif next_fact_name == "other_income_lkr": question_context = "Ask if the user has *other* income sources (e.g., bank interest, rental income, a side business). Explain this needs to be added to their total profit. If none, they can say '0'."
                elif next_fact_name == "qualifying_payments": question_context = "Ask for the user's total 'Qualifying Payments' (e.g., donations, educational expenses) for the year. Explain this is a key 'trick' to reduce their taxable income. If they have none, they can say '0'."
                
                prompt = f"You are an expert tax advisor. Your current task: {question_context}. Please generate one simple, friendly question for the user based *only* on the task."
                response = question_model.generate_content(prompt)
                st.session_state.current_question = response.text 
                return st.session_state.current_question 

    if st.session_state.stage == "PHASE_2_CALCULATING":
        wm = st.session_state.working_memory
        
        st.chat_message("assistant").markdown("Great, I have all your initial info. Now, I'll calculate your total profit and run the inference engine...")
        
        with st.spinner("Calling Currency API..."):
            freelance_profit_lkr = 0.0
            if wm.get("profit_currency") == "LKR":
                freelance_profit_lkr = wm.get("profit_amount") or 0.0
            elif wm.get("profit_currency") and wm.get("profit_amount"):
                rate = get_live_lkr_rate(wm["profit_currency"])
                if not rate:
                    st.error("Currency conversion failed. Using 0.0 for freelance profit.")
                else:
                    freelance_profit_lkr = (wm.get("profit_amount") or 0.0) * rate
            
            other_income = wm.get('other_income_lkr') or 0.0
            total_profit = freelance_profit_lkr + other_income
            qualifying_payments = wm.get('qualifying_payments') or 0.0
            
            wm['annual_profit_lkr'] = total_profit
            wm['qualifying_payments'] = qualifying_payments
            
            st.info(f"Final Calculation: Total Profit (LKR {total_profit:,.2f}) - Deductions (LKR {qualifying_payments:,.2f})")

        with st.spinner("Running logical inference engine..."):
            engine = TaxAdvisorEngine()
            engine.reset()
            engine.report = [] 
            
            engine.declare(FreelancerProfile(
                annual_profit_lkr=wm.get('annual_profit_lkr') or 0.0,
                qualifying_payments=wm.get('qualifying_payments') or 0.0,
                income_source=wm.get('income_source') or 'other',
                remitted_to_sl=wm.get('is_remitted') or False,
                revenue_lkr=wm.get('annual_revenue_lkr') or 0.0
            ))
            
            engine.run()
        
        st.session_state.stage = "PHASE_3_COMPLETE"
        final_report_list = engine.report 
        final_report_list.insert(0, "### Your Final Tax Report\nHere is a summary of my findings based on your profile:")
        final_report_list.append("\n\n---\n**You can now ask me follow-up questions about your report.** (e.g., 'Why is my tax 15%?' or 'What is a qualifying payment?')")
        
        return final_report_list 

    elif st.session_state.stage == "PHASE_3_COMPLETE":
        with st.spinner("Thinking..."):
            prompt = f"""
            You are an expert tax advisor. You have just given the user their final report.
            The user is now asking a follow-up question.
            Here is the user's profile: {st.session_state.working_memory}
            User's new question: "{user_answer}"
            Please answer this question in a helpful, conversational way.
            """
            response = question_model.generate_content(prompt)
            return response.text

if not st.session_state.chat_history:
    with st.chat_message("assistant"):
        st.markdown(st.session_state.current_question)
        st.session_state.chat_history.append({"role": "assistant", "content": st.session_state.current_question})

if prompt := st.chat_input("Your response..."):
    st.session_state.chat_history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    response_data = get_expert_response(prompt)
    
    if isinstance(response_data, list):
        for message_text in response_data:
            st.chat_message("assistant").markdown(message_text)
            st.session_state.chat_history.append({"role": "assistant", "content": message_text})
    else:
        st.chat_message("assistant").markdown(response_data)
        st.session_state.chat_history.append({"role": "assistant", "content": response_data})