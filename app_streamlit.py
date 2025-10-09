import streamlit as st
import subprocess
import tempfile
import os
import shutil
import base64
from pathlib import Path

# --- Configurações da Página e Estilos ---
st.set_page_config(page_title="Conversor DOC/PDF", page_icon="📄", layout="centered")

# Injeta CSS customizado para um design de tema escuro, minimalista e compacto
st.markdown("""
<style>
    /* Tema Escuro Minimalista */
    .stApp {
        background-color: #0E1117; /* Fundo escuro padrão do Streamlit */
    }

    /* Card principal que engloba toda a aplicação */
    .main-card {
        background-color: #161B22; /* Um tom mais claro que o fundo (estilo GitHub) */
        border-radius: 12px;
        padding: 35px;
        border: 1px solid #30363d;
        box-shadow: 0 8px 24px rgba(0,0,0,0.4);
        margin-top: -50px; /* Puxa o card para cima para um visual mais compacto */
    }

    /* Oculta o cabeçalho e rodapé padrão do Streamlit */
    header, footer {
        visibility: hidden;
    }

    /* Cores de Texto */
    body, h1, h2, h3, .stMarkdown, .stRadio label, .stTextInput label, .stFileUploader label, .stButton>button {
        color: #FAFAFA !important; /* Texto principal branco */
    }
    .st-emotion-cache-16txtl3, .st-emotion-cache-1kyxreq { /* Cor de subtítulos e descrições */
        color: #8b949e !important;
    }

    /* Botão Principal de Ação */
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        padding: 12px 0;
        font-size: 1.1em;
        font-weight: bold;
        background-color: #238636; /* Verde GitHub para destaque */
        border: 1px solid #30a14e;
        transition: background-color 0.2s, border-color 0.2s;
    }
    .stButton>button:hover {
        background-color: #2ea043;
        border-color: #38b153;
        color: white !important;
    }
    
    /* Botão Secundário (Ex: Iniciar Nova Tarefa) */
    .secondary-button-container .stButton>button {
        background-color: #21262d;
        border: 1px solid #30363d;
    }
     .secondary-button-container .stButton>button:hover {
        background-color: #30363d;
        border-color: #8b949e;
    }

    /* Estilo do File Uploader */
    .stFileUploader {
        border: 2px dashed #30363d;
        background-color: #0d1117;
        padding: 20px;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)

# --- Funções Auxiliares ---

def trigger_download(file_path):
    """Gera o script para iniciar o download de um arquivo automaticamente."""
    with open(file_path, "rb") as f:
        data = f.read()
    b64 = base64.b64encode(data).decode()
    
    href = f'<a href="data:application/octet-stream;base64,{b64}" download="{os.path.basename(file_path)}" id="autodownload-link" style="display: none;"></a>'
    js_script = (
        '<script>'
        '    setTimeout(function() {'
        "        var link = document.getElementById('autodownload-link');"
        '        if (link) { link.click(); }'
        '    }, 1000);'
        '</script>'
    )
    st.markdown(href, unsafe_allow_html=True)
    st.html(js_script)

def process_files(chosen_option_number, output_filename, uploaded_files):
    """Executa o script de backend e retorna os resultados."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        for file in uploaded_files:
            with open(temp_path / file.name, "wb") as f:
                f.write(file.getbuffer())

        source_script_path = Path(__file__).parent / "doc_pdf.py"
        if source_script_path.exists():
            shutil.copy(source_script_path, temp_path)
        else:
            return {'error': "Erro crítico: O arquivo doc_pdf.py não foi encontrado no repositório."}

        command = ["python", "-u", "doc_pdf.py"]
        process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, cwd=temp_path,
            encoding='utf-8', errors='replace'
        )
        
        input_data = f"{chosen_option_number}\n"
        if chosen_option_number in ["1", "2", "3"]:
            input_data += f"{output_filename}\n"
        
        full_log = process.communicate(input=input_data)[0]
        
        final_output_path = None
        output_data = None
        individual_files = {}

        if chosen_option_number in ["1", "2", "3"]:
            path_to_check = temp_path / output_filename
            if path_to_check.exists():
                final_output_path = path_to_check
                with open(final_output_path, "rb") as f:
                    output_data = f.read()
        elif chosen_option_number == '4':
            individual_pdfs_dir = temp_path / "temp_pdfs_individuais"
            if individual_pdfs_dir.exists():
                for pdf_path in individual_pdfs_dir.glob("*.pdf"):
                    with open(pdf_path, "rb") as f:
                        individual_files[pdf_path.name] = f.read()
                        
        return {
            'log': full_log,
            'output_filename': output_filename,
            'output_data': output_data,
            'individual_files': individual_files
        }

# --- Inicialização do Estado da Sessão ---
if 'page' not in st.session_state:
    st.session_state.page = 'main'
    st.session_state.results = None
    st.session_state.file_uploader_key = 0

# --- TELA PRINCIPAL (CONFIGURAÇÃO) ---
if st.session_state.page == 'main':
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    
    st.title("📄 Conversor de Documentos")
    st.markdown("Otimize suas tarefas com documentos de forma rápida e eficiente.")
    st.divider()

    st.subheader("Passo 1: Escolha a operação")
    opcoes = {
        "1. Converter Word → PDFs e Compactar (ZIP)": "1",
        "2. Converter Word → PDFs e Unir em um PDF": "2",
        "3. Apenas Unir PDFs Existentes": "3",
        "4. Apenas Converter Word → PDFs Individuais": "4"
    }
    chosen_option_label = st.radio("Selecione uma opção:", list(opcoes.keys()), label_visibility="collapsed")
    chosen_option_number = opcoes[chosen_option_label]
    
    st.subheader("Passo 2: Configure a saída")
    output_filename = ""
    if chosen_option_number in ["1", "2", "3"]:
        default_name = "Documentos_Compactados.zip" if chosen_option_number == "1" else "Documentos_Unidos.pdf"
        output_filename = st.text_input("Nome do arquivo de saída:", value=default_name)
    else:
        st.info("Nesta opção, os arquivos manterão seus nomes originais.")

    st.subheader("Passo 3: Envie os arquivos")
    file_types = ["doc", "docx"] if chosen_option_number in ["1", "2", "4"] else ["pdf"]
    uploaded_files = st.file_uploader(
        "Arraste ou selecione seus arquivos aqui",
        type=file_types,
        accept_multiple_files=True,
        key=f"file_uploader_{st.session_state.file_uploader_key}"
    )

    st.divider()
    
    if st.button("🚀 Processar Arquivos"):
        if chosen_option_number in ["1", "2", "3"] and not output_filename.strip():
            st.error("ERRO: Por favor, forneça um nome para o arquivo de saída.")
        elif not uploaded_files:
            st.warning("ATENÇÃO: Por favor, envie pelo menos um arquivo para continuar.")
        else:
            with st.spinner("Processando, aguarde..."):
                results = process_files(chosen_option_number, output_filename, uploaded_files)
                st.session_state.results = results
                st.session_state.page = 'results'
                st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

# --- TELA DE RESULTADOS ---
elif st.session_state.page == 'results':
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    
    st.title("✅ Processo Concluído!")
    results = st.session_state.results

    if results.get('error'):
        st.error(results['error'])
    else:
        # Extrai relatórios do log
        log_lines = results['log'].splitlines()
        failed_conversion_files, blank_files = [], []
        is_in_failure_report = False
        for line in log_lines:
            if "RELATÓRIO DE FALHAS DE CONVERSÃO" in line: is_in_failure_report = True
            elif is_in_failure_report and "---" in line: is_in_failure_report = False
            elif is_in_failure_report and line.strip().startswith('-'):
                failed_conversion_files.append(line.strip().split('-', 1)[1].strip())
            elif "ficou com 0 páginas após a limpeza e será descartado" in line:
                try: blank_files.append(line.split("'")[1])
                except IndexError: pass
        
        # Exibe resultados
        st.header("Resultados")
        if results.get('output_data'):
            st.success(f"Seu arquivo **{results['output_filename']}** está pronto!")
            st.write("O download iniciará automaticamente.")
            trigger_download(results['output_filename'])
            st.download_button(
                label=f"📥 Baixar '{results['output_filename']}' Manualmente",
                data=results['output_data'],
                file_name=results['output_filename']
            )
        elif results.get('individual_files'):
            st.success("Os arquivos foram convertidos individualmente com sucesso!")
            for name, data in results['individual_files'].items():
                st.download_button(label=f"📥 Baixar {name}", data=data, file_name=name)
        else:
            st.error("Nenhum arquivo final foi gerado. Verifique os relatórios abaixo.")
        
        st.divider()

        # Exibe relatórios de controle
        if failed_conversion_files or blank_files:
            st.header("Relatório de Processamento")
            if failed_conversion_files:
                st.warning("⚠️ Falhas na Conversão")
                st.write("Os seguintes arquivos não puderam ser convertidos:")
                st.json(failed_conversion_files)
            if blank_files:
                st.info("ℹ️ Arquivos Vazios")
                st.write("Os seguintes arquivos foram descartados por estarem em branco:")
                st.json(blank_files)
        
        with st.expander("Ver logs de execução detalhados..."):
            st.text_area("Log:", value=results['log'], height=300)

    st.divider()
    st.markdown('<div class="secondary-button-container">', unsafe_allow_html=True)
    if st.button("🎉 Iniciar Nova Tarefa"):
        st.session_state.page = 'main'
        st.session_state.results = None
        st.session_state.file_uploader_key += 1
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

