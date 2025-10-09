import streamlit as st
import subprocess
import tempfile
import os
import io
import shutil
import base64
from pathlib import Path

st.set_page_config(page_title="Conversor DOC/PDF", page_icon="📄", layout="centered")

def trigger_download(file_path):
    """Gera um link de download e usa JavaScript para 'clicá-lo'."""
    with open(file_path, "rb") as f:
        data = f.read()
    b64 = base64.b64encode(data).decode()
    href = f'<a href="data:application/octet-stream;base64,{b64}" download="{os.path.basename(file_path)}" id="download-link" style="display: none;">Download</a>'
    # O '"""' adicional que estava aqui foi removido
    js = f"""
    <script>
        setTimeout(function() {{
            var link = document.getElementById('download-link');
            if (link) {{
                link.click();
            }}
        }}, 500);
    </script>
    """
    st.markdown(href, unsafe_allow_html=True)
    st.html(js)

st.title("📄 Conversor e Organizador de Documentos")
st.divider()

# --- PASSO 1: Escolher a Operação ---
st.subheader("Passo 1: Escolha a operação desejada")
opcoes = {
    "1. Converter Word → PDFs Individuais e Compactar (ZIP)": "1",
    "2. Converter Word → PDFs e Unir em um Único PDF": "2",
    "3. Apenas Unir PDFs Existentes": "3",
    "4. Apenas Converter Word → PDFs Individuais (sem unir ou compactar)": "4"
}
chosen_option_label = st.radio("Selecione uma opção:", list(opcoes.keys()))
chosen_option_number = opcoes[chosen_option_label]

# --- PASSO 2: Nomear o Arquivo ---
output_filename = ""
if chosen_option_number in ["1", "2", "3"]:
    st.subheader("Passo 2: Dê um nome ao arquivo final")
    default_name = ""
    if chosen_option_number == "1":
        default_name = "Documentos_Compactados.zip"
    elif chosen_option_number in ["2", "3"]:
        default_name = "Documentos_Unidos.pdf"
    
    output_filename = st.text_input("Nome do arquivo de saída:", value=default_name)

# --- PASSO 3: Fazer Upload ---
st.subheader("Passo 3: Envie seus arquivos")
file_types = ["doc", "docx"] if chosen_option_number in ["1", "2", "4"] else ["pdf"]
uploaded_files = st.file_uploader(
    f"Envie seus arquivos (.{', .'.join(file_types)})",
    type=file_types,
    accept_multiple_files=True
)

# --- PASSO 4: Executar ---
st.divider()
executar = st.button("🚀 Executar Operação")

if executar:
    # Validações
    if chosen_option_number in ["1", "2", "3"] and not output_filename.strip():
        st.error("ERRO: Por favor, forneça um nome para o arquivo de saída no Passo 2.")
        st.stop()
    if not uploaded_files:
        st.warning("ATENÇÃO: Por favor, envie pelo menos um arquivo no Passo 3 para continuar.")
        st.stop()

    temp_dir = tempfile.TemporaryDirectory()
    temp_path = Path(temp_dir.name)

    for file in uploaded_files:
        with open(temp_path / file.name, "wb") as f:
            f.write(file.getbuffer())

    source_script_path = Path(__file__).parent / "doc_pdf.py"
    if source_script_path.exists():
        shutil.copy(source_script_path, temp_path)
    else:
        st.error("Erro crítico: O arquivo doc_pdf.py não foi encontrado no repositório.")
        temp_dir.cleanup()
        st.stop()

    with st.spinner("Processando, aguarde... Isso pode levar alguns minutos..."):
        command = ["python", "-u", "doc_pdf.py"]
        process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, cwd=temp_path,
            encoding='utf-8', errors='replace'
        )

        input_data = chosen_option_number + "\n"
        if chosen_option_number in ["1", "2", "3"]:
            input_data += output_filename + "\n"
        
        try:
            process.stdin.write(input_data)
            process.stdin.close()
        except (IOError, BrokenPipeError):
            st.error("Ocorreu um erro ao comunicar com o processo de backend.")
            error_output = process.communicate()[0]
            st.text_area("Log de Erro:", value=error_output, height=200)
            temp_dir.cleanup()
            st.stop()

        # --- CORREÇÃO: Coletar todo o log antes de exibir ---
        stdout_buffer = io.StringIO()
        for line in iter(process.stdout.readline, ''):
            stdout_buffer.write(line)
        process.stdout.close()
        process.wait()
    
    st.success("✅ Processo concluído!")

    full_log = stdout_buffer.getvalue()
    log_lines = full_log.splitlines()

    with st.expander("Ver logs de execução detalhados..."):
        st.text_area("Log:", value=full_log, height=300)

    failed_conversion_files = []
    blank_files = []
    is_in_failure_report = False

    for line in log_lines:
        if "RELATÓRIO DE FALHAS DE CONVERSÃO" in line:
            is_in_failure_report = True
            continue
        if is_in_failure_report and "-----------------------------------------" in line:
            is_in_failure_report = False
            continue
        if is_in_failure_report and line.strip().startswith('-'):
            failed_conversion_files.append(line.strip().split('-', 1)[1].strip())
        if "ficou com 0 páginas após a limpeza e será descartado" in line:
            try:
                blank_files.append(line.split("'")[1])
            except IndexError:
                pass

    if failed_conversion_files:
        st.warning("⚠️ Relatório de Falhas na Conversão")
        st.write("Os seguintes arquivos não puderam ser convertidos e foram ignorados:")
        st.json(failed_conversion_files)

    if blank_files:
        st.info("ℹ️ Relatório de Arquivos Vazios")
        st.write("Os seguintes arquivos foram descartados por estarem em branco:")
        st.json(blank_files)

    st.divider()
    st.header("Resultados:")
    
    final_output_path = None
    if chosen_option_number in ["1", "2", "3"]:
        path_to_check = temp_path / output_filename
        if path_to_check.exists():
            final_output_path = path_to_check
    
    if final_output_path:
        st.success(f"Seu arquivo '{output_filename}' está pronto!")
        st.write("O download deve iniciar automaticamente. Se não iniciar, use o botão abaixo.")
        trigger_download(final_output_path)
        with open(final_output_path, "rb") as f:
            st.download_button(
                label=f"📥 Baixar '{output_filename}' manualmente",
                data=f,
                file_name=output_filename
            )
    elif chosen_option_number == '4':
        st.success("Os arquivos foram convertidos individualmente com sucesso!")
        st.write("Baixe os PDFs individuais abaixo:")
        individual_pdfs = list((temp_path / "temp_pdfs_individuais").glob("*.pdf"))
        if individual_pdfs:
            for pdf_path in individual_pdfs:
                with open(pdf_path, "rb") as f:
                    st.download_button(
                        label=f"📥 Baixar {pdf_path.name}", data=f, file_name=pdf_path.name
                    )
        else:
            st.info("Nenhum PDF individual foi gerado. Verifique os relatórios acima.")
    else:
        st.error("Nenhum arquivo final foi gerado. Verifique os relatórios e logs acima para entender o motivo.")
        
    temp_dir.cleanup()
