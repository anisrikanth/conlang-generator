import streamlit as st
import random
import copy
import os
import spacy
from unidecode import unidecode
from gtts import gTTS
import io

st.set_page_config(page_title="Universal Syntax Aligner", layout="wide")

if 'slang_dict' not in st.session_state:
    st.session_state.slang_dict = {}
if 'grammar_presets' not in st.session_state:
    st.session_state.grammar_presets = {}

SUPPORTED_LANGUAGES = {
    "English": "en_core_web_sm",
    "Spanish": "es_core_news_sm",
    "French": "fr_core_news_sm",
    "German": "de_core_news_sm",
    "Chinese (Mandarin)": "zh_core_web_sm",
    "Japanese": "ja_core_news_sm",
    "Russian": "ru_core_news_sm"
}

@st.cache_resource
def load_nlp(model_name):
    try:
        return spacy.load(model_name)
    except OSError:
        st.info(f"Downloading linguistic model '{model_name}' for the first time... This will take a minute.")
        os.system(f"python -m spacy download {model_name}")
        return spacy.load(model_name)

POS_TAGS = {
    'S': {'label': 'Subject', 'bg': '#DBEAFE', 'text': '#1D4ED8'},
    'V': {'label': 'Verb Root', 'bg': '#FEE2E2', 'text': '#B91C1C'},
    'O': {'label': 'Object', 'bg': '#D1FAE5', 'text': '#047857'},
    'ADJ': {'label': 'Adjective', 'bg': '#F3E8FF', 'text': '#6D28D9'},
    'ADV': {'label': 'Adverb', 'bg': '#FAE8FF', 'text': '#A21CAF'},
    'PREP': {'label': 'Preposition', 'bg': '#CCFBF1', 'text': '#0F766E'},
    'DET': {'label': 'Determiner', 'bg': '#F1F5F9', 'text': '#475569'},
    'AUX': {'label': 'Auxiliary', 'bg': '#FEF3C7', 'text': '#B45309'},
    'CONJ': {'label': 'Conjunction', 'bg': '#FCE7F3', 'text': '#BE185D'},
}

MATCH = 3
MISMATCH = -2
GAP = -2

def generate_audio(text, mode):
    """Generates an mp3 audio file in memory using an accent that matches the flavor."""
    if "Creole" in mode:
        lang_code = 'nl'
        tld = 'nl'
    elif "Islander" in mode:
        lang_code = 'id' 
        tld = 'co.id'
    elif "Nordic" in mode:
        lang_code = 'sv'
        tld = 'se'
    else:
        lang_code = 'eo'
        tld = 'com'

    try:
        tts = gTTS(text=text, lang=lang_code, tld=tld)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp
    except Exception as e:
        return None

def generate_faux_word(source_word, mode):
    word = source_word.lower()
    
    dict_key = f"{mode}_{word}"
    if dict_key in st.session_state.slang_dict:
        res = st.session_state.slang_dict[dict_key]
        return res.capitalize() if source_word.istitle() else res
        
    res = word
    
    if "Creole" in mode:
        if word in ['i', 'me', 'my']: return 'mi'
        if word in ['the', 'this', 'that']: return 'di'
        if word in ['a', 'an']: return 'wan'
        if word in ['you', 'your']: return 'yu'
        if word in ['we', 'our']: return 'wi'
        if word in ['is', 'are', 'am', 'was', 'were']: return 'de' 
        
        res = res.replace('th', 'd').replace('ing', 'in')
        if res.endswith('er'): res = res[:-2] + 'a'
        elif res.endswith('le'): res = res[:-2] + 'el'
        res = res.replace('c', 'k').replace('q', 'k')
        
    elif "Islander" in mode:
        if word in ['i', 'me', 'my']: return 'mi'
        if word in ['the', 'a', 'an']: return 'la'
        if word in ['you', 'your']: return 'tu'
        
        vowels = 'aeiou'
        consonants = 'ptkmnls'
        res = ""
        for char in word:
            if char in consonants or char in vowels:
                res += char
            elif char.isalpha():
                res += random.choice(consonants)
                
        if len(res) > 0 and res[-1] not in vowels:
            res += random.choice(vowels)

    elif "Nordic" in mode:
        if word in ['the', 'this', 'that', 'a', 'an']: return 'das'
        if word in ['i', 'me', 'my']: return 'ik'
        if word in ['you', 'your']: return 'du'
        if word in ['is', 'are', 'am']: return 'ist'
        
        res = res.replace('th', 'd').replace('w', 'v').replace('sh', 'sch').replace('y', 'j')
        res = res.replace('c', 'k')
        
        new_res = ""
        for char in res:
            if char == 'o' and random.random() > 0.5: new_res += 'ö'
            elif char == 'u' and random.random() > 0.5: new_res += 'ü'
            elif char == 'a' and random.random() > 0.8: new_res += 'ä'
            else: new_res += char
        res = new_res
        
        if res.endswith('tion'): res = res[:-4] + 'zion'
        
    elif "Alien/Slang" in mode:
        vowels = "aeiou"
        consonants = "bdfghklmnprstvwyz"
        length = random.randint(2, 6)
        res = "".join(random.choice(consonants) if random.random() > 0.4 else random.choice(vowels) for _ in range(length))
        
    st.session_state.slang_dict[dict_key] = res
    return res.capitalize() if source_word.istitle() else res

def parse_universal_sentence(text, mode, nlp_model):
    doc = nlp_model(text)
    structure = []
    vocab_source = {key: [] for key in POS_TAGS.keys()}
    vocab_con = {key: [] for key in POS_TAGS.keys()}

    for token in doc:
        if token.is_punct: continue

        tag = None
        if token.dep_ in ['nsubj', 'nsubjpass', 'csubj']: tag = 'S'
        elif token.dep_ in ['dobj', 'pobj', 'attr', 'obj', 'iobj']: tag = 'O'
        elif token.pos_ == 'VERB': tag = 'V'
        elif token.pos_ == 'ADJ': tag = 'ADJ'
        elif token.pos_ == 'ADV': tag = 'ADV'
        elif token.pos_ == 'ADP': tag = 'PREP'
        elif token.pos_ == 'DET': tag = 'DET'
        elif token.pos_ in ['AUX', 'PART']: tag = 'AUX'
        elif token.pos_ in ['CCONJ', 'SCONJ']: tag = 'CONJ'
        elif token.pos_ in ['NOUN', 'PRON', 'PROPN']: tag = 'O'

        if tag:
            structure.append(tag)
            vocab_source[tag].append(token.text)
            
            latin_text = unidecode(token.text)
            clean_latin = ''.join(e for e in latin_text if e.isalnum())
            if not clean_latin: clean_latin = "x" 
            
            vocab_con[tag].append(generate_faux_word(clean_latin, mode))

    return structure, vocab_source, vocab_con

def align_grammar(seq1, seq2):
    m, n = len(seq1), len(seq2)
    matrix = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(m + 1): matrix[i][0] = i * GAP
    for j in range(n + 1): matrix[0][j] = j * GAP

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            match_score = MATCH if seq1[i-1] == seq2[j-1] else MISMATCH
            diag = matrix[i-1][j-1] + match_score
            up = matrix[i-1][j] + GAP
            left = matrix[i][j-1] + GAP
            matrix[i][j] = max(diag, up, left)

    i, j = m, n
    align1, align2, symbols = [], [], []
    match_count = 0

    while i > 0 or j > 0:
        if i > 0 and j > 0 and matrix[i][j] == matrix[i-1][j-1] + (MATCH if seq1[i-1] == seq2[j-1] else MISMATCH):
            align1.insert(0, seq1[i-1])
            align2.insert(0, seq2[j-1])
            if seq1[i-1] == seq2[j-1]:
                symbols.insert(0, 'MATCH')
                match_count += 1
            else:
                symbols.insert(0, 'MISMATCH')
            i -= 1; j -= 1
        elif i > 0 and matrix[i][j] == matrix[i-1][j] + GAP:
            align1.insert(0, seq1[i-1])
            align2.insert(0, 'GAP')
            symbols.insert(0, 'GAP')
            i -= 1
        else:
            align1.insert(0, 'GAP')
            align2.insert(0, seq2[j-1])
            symbols.insert(0, 'GAP')
            j -= 1

    max_length = max(m, n)
    similarity_percent = round((match_count / max_length) * 100) if max_length > 0 else 0

    return align1, align2, symbols, similarity_percent

def mutate_structure(source_structure, target_similarity):
    if not source_structure: return [], None, "Unknown"
    
    best_structure = []
    best_diff = float('inf')
    best_alignment = None

    for _ in range(300):
        candidate = list(source_structure)
        num_mutations = random.randint(1, max(1, len(source_structure) * 2))

        for _ in range(num_mutations):
            mutation_type = random.random()
            if mutation_type < 0.7 and len(candidate) > 1:
                idx1, idx2 = random.sample(range(len(candidate)), 2)
                candidate[idx1], candidate[idx2] = candidate[idx2], candidate[idx1]
            elif mutation_type < 0.85:
                random_tag = random.choice(['AUX', 'PREP', 'DET', 'CONJ'])
                idx = random.randint(0, len(candidate))
                candidate.insert(idx, random_tag)
            elif len(candidate) > 2:
                idx = random.randint(0, len(candidate) - 1)
                candidate.pop(idx)

        alignment = align_grammar(source_structure, candidate)
        diff = abs(alignment[3] - target_similarity)

        if diff < best_diff:
            best_diff = diff
            best_structure = candidate
            best_alignment = alignment

    prefixes = ['Neo-', 'Proto-', 'Pseudo-', 'Alt-', 'Lingo-']
    roots = ['Lang', 'Dialect', 'Tongue', 'Speak', 'Slang']
    name = random.choice(prefixes) + random.choice(roots)

    return best_structure, best_alignment, name

def construct_sentence(structure, vocab_queues, lang_name=""):
    v_dict = copy.deepcopy(vocab_queues)
    words = []
    missing_tags = []
    for tag in structure:
        if tag in v_dict and len(v_dict[tag]) > 0:
            words.append(v_dict[tag].pop(0))
        else:
            if tag not in missing_tags:
                missing_tags.append(tag)
                
            particle_key = f"particle_{lang_name}_{tag}"
            custom_particle = st.session_state.get(particle_key, "").strip()
            
            if custom_particle:
                words.append(custom_particle)
            else:
                words.append(f"[{tag.lower()}]")
    
    sentence = " ".join(words)
    return sentence.capitalize() if sentence else "", missing_tags

def render_tag(tag):
    if tag == 'GAP':
        return f'<div style="display:inline-block; margin:4px; padding:8px 16px; border:2px dashed #cbd5e1; border-radius:8px; color:#94a3b8; font-family:monospace; font-size:14px; font-weight:bold;">GAP</div>'
    t = POS_TAGS.get(tag, {'label': tag, 'bg': '#e2e8f0', 'text': '#0f172a'})
    return f'<div style="display:inline-block; margin:4px; padding:8px 16px; background-color:{t["bg"]}; color:{t["text"]}; border-radius:8px; font-weight:bold; font-size:14px; box-shadow:0 1px 2px rgba(0,0,0,0.05); border:1px solid rgba(0,0,0,0.05);">{t["label"]}</div>'

def main():
    st.title("Universal Conlang Generator")
    st.markdown("Input a sentence in **any supported language**. The engine uses Universal Dependencies to extract its grammatical structure and `unidecode` to transliterate non-Latin scripts before mutation.")
    st.divider()

    col_lang, col_input = st.columns([1, 2])
    with col_lang:
        source_lang = st.selectbox("Input Language:", list(SUPPORTED_LANGUAGES.keys()))
    with col_input:
        default_sentences = {
            "English": "The quick cat eats the fish",
            "Spanish": "El gato rápido come el pescado",
            "French": "Le chat rapide mange le poisson",
            "German": "Die schnelle Katze frisst den Fisch",
            "Chinese (Mandarin)": "那只快猫吃鱼",
            "Japanese": "速い猫は魚を食べる",
            "Russian": "Быстрая кошка ест рыбу"
        }
        user_sentence = st.text_input("Enter a sentence:", default_sentences.get(source_lang, ""))
    
    col1, col2 = st.columns(2)
    with col1:
        linguistic_mode = st.selectbox(
            "Linguistic Flavor (Vocabulary):", 
            ["Creole (English-based)", "Islander (Strict Vowels)", "Nordic (Harsh & Umlauts)", "Alien/Slang (Random Mapping)"]
        )
    with col2:
        preset_options = ["Auto-Mutate by Similarity"] + list(st.session_state.grammar_presets.keys())
        grammar_logic = st.selectbox("Grammar Target:", preset_options)
        
    if grammar_logic == "Auto-Mutate by Similarity":
        target_similarity = st.slider(f"Target Similarity to {source_lang} (%)", min_value=0, max_value=100, value=60, step=1)
    
    input_fingerprint = f"{user_sentence}|{source_lang}|{linguistic_mode}|{target_similarity if grammar_logic == 'Auto-Mutate by Similarity' else grammar_logic}"
    
    clicked_mutate = st.button("Extract & Mutate")
    
    if st.session_state.get('last_fingerprint') != input_fingerprint or clicked_mutate or 'current_structure' not in st.session_state:
        st.session_state.last_fingerprint = input_fingerprint
        
        if user_sentence.strip():
            model_name = SUPPORTED_LANGUAGES[source_lang]
            nlp_model = load_nlp(model_name)
            
            source_structure, vocab_source, vocab_con = parse_universal_sentence(user_sentence, linguistic_mode, nlp_model)
            
            if source_structure:
                st.session_state.source_structure = source_structure
                st.session_state.vocab_source = vocab_source
                st.session_state.vocab_con = vocab_con
                
                if grammar_logic == "Auto-Mutate by Similarity":
                    conlang_structure, alignment, conlang_name = mutate_structure(source_structure, target_similarity)
                    st.session_state.current_structure = conlang_structure
                    st.session_state.current_name = conlang_name
                    st.session_state.current_alignment = alignment
                else:
                    conlang_structure = st.session_state.grammar_presets[grammar_logic]
                    conlang_name = grammar_logic
                    alignment = align_grammar(source_structure, conlang_structure)
                    st.session_state.current_structure = conlang_structure
                    st.session_state.current_name = conlang_name
                    st.session_state.current_alignment = alignment
            else:
                st.warning("Could not extract grammatical structure. Try a simpler sentence!")
                if 'current_structure' in st.session_state:
                    del st.session_state['current_structure']

    if 'current_structure' in st.session_state:
        source_structure = st.session_state.source_structure
        conlang_structure = st.session_state.current_structure
        conlang_name = st.session_state.current_name
        align1, align2, symbols, similarity_percent = st.session_state.current_alignment

        st.subheader("Needleman-Wunsch Syntax Alignment")
        
        html1 = "".join([render_tag(t) for t in align1])
        html2 = "".join([render_tag(t) for t in align2])

        st.markdown(f'<div style="margin-bottom:8px; font-size:14px; color:#64748b; font-weight:bold;">{source_lang}</div>{html1}', unsafe_allow_html=True)
        st.markdown(f'<div style="margin-top:16px; margin-bottom:8px; font-size:14px; color:#818cf8; font-weight:bold;">{conlang_name}</div>{html2}', unsafe_allow_html=True)
        
        match_color = "green" if similarity_percent >= 50 else "orange"
        st.markdown(f"<div style='margin-top:24px; font-weight:bold;'>Grammatical Match: <span style='color:{match_color}'>{similarity_percent}%</span></div>", unsafe_allow_html=True)
        st.divider()

        st.subheader("Resulting Sentences & Pronunciation")
        
        src_sentence, _ = construct_sentence(source_structure, st.session_state.vocab_source, source_lang)
        con_sentence, missing_tags = construct_sentence(conlang_structure, st.session_state.vocab_con, conlang_name)

        col1, col2 = st.columns(2)
        with col1:
            st.info(f"**Standard {source_lang} (Parsed)**\n\n\"{src_sentence}\"")
        with col2:
            st.success(f"**Your Conlang ({conlang_name})**\n\n\"{con_sentence}\"")
            
            # --- AUDIO PLAYER INJECTION ---
            is_complete = "[" not in con_sentence and "]" not in con_sentence
            if is_complete and con_sentence:
                audio_bytes = generate_audio(con_sentence, linguistic_mode)
                if audio_bytes:
                    st.audio(audio_bytes, format='audio/mp3')
            elif not is_complete:
                st.caption("Fill in the missing grammatical particles below to enable audio playback!")

        if missing_tags:
            st.divider()
            st.subheader("Invent Grammatical Particles")
            st.markdown(f"The **{conlang_name}** grammar structure requires functional markers that didn't exist in your source sentence. Give them a word!")
            
            cols = st.columns(min(len(missing_tags), 4))
            suggestions = ["na", "ko", "te", "le", "wa", "ga", "ni", "de", "ba"]
            
            for idx, tag in enumerate(missing_tags):
                with cols[idx % len(cols)]:
                    particle_key = f"particle_{conlang_name}_{tag}"
                    label = POS_TAGS.get(tag, {}).get('label', tag)
                    suggestion = suggestions[idx % len(suggestions)]
                    st.text_input(f"[{tag.lower()}] ({label}):", key=particle_key, placeholder=f"e.g., {suggestion}")

        if grammar_logic == "Auto-Mutate by Similarity":
            st.divider()
            st.subheader("Save this Grammar Preset")
            st.markdown("Like this specific grammatical structure? Save it to test other languages against it!")
            preset_name = st.text_input("Preset Name:", value=st.session_state.current_name)
            if st.button("Save Preset"):
                st.session_state.grammar_presets[preset_name] = st.session_state.current_structure
                st.success(f"Saved! You can now select '{preset_name}' from the Grammar Target dropdown at the top.")

if __name__ == "__main__":
    main()
