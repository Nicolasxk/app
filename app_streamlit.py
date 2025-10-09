# app_streamlit.py
# Interface Streamlit para o script original doc_pdf.py
# Rodar com: streamlit run app_streamlit.py

import streamlit as st
import subprocess
import tempfile
import os
import io
import shutil
from pathlib import Path

st.set_page_config(page_title="Conversor DOC/PDF", page_icon="📄", layout="centered")

st.title("📄 Conversor e Organizador de Documentos")
st.divider()

# Upload de arquivos
uploaded_files = st.file_uploader(
    "Envie seus arquivos (.doc, .docx ou .pdf)",
    type=["doc", "docx", "pdf"],
    accept_multiple_files=True
)

# Seleção de opções
st.subheader("Escolha as operações desejadas:")
opcoes = {
    "1. Converter Word → PDFs Individuais e Compactar (ZIP)": "1",
    "2. Converter Word → PDFs e Unir em um Único PDF": "2",
    "3. Apenas Unir PDFs Existentes": "3",
    "4. Apenas Converter Word → PDFs Individuais (sem unir ou compactar)": "4"
}

opcao_escolhida = st.radio(
    "Selecione uma opção:",
    list(opcoes.keys())
)

executar = st.button("🚀 Executar Operação")

if executar:
    if not uploaded_files:
        st.warning("Por favor, envie pelo menos um arquivo para continuar.")
        st.stop()

    with st.spinner("Processando, aguarde..."):
        # Criar diretório temporário
        temp_dir = tempfile.TemporaryDirectory()
        temp_path = Path(temp_dir.name)
        uploaded_paths = []

        for file in uploaded_files:
            dest = temp_path / file.name
            with open(dest, "wb") as f:
                f.write(file.getbuffer())
            uploaded_paths.append(dest)

        # --- INÍCIO DA CORREÇÃO ---
        # Encontre e copie o script doc_pdf.py para o diretório temporário
        source_script_path = Path(__file__).parent / "doc_pdf.py"
        if source_script_path.exists():
            shutil.copy(source_script_path, temp_path)
        else:
            st.error("Erro crítico: O arquivo doc_pdf.py não foi encontrado no repositório.")
            st.stop()
        # --- FIM DA CORREÇÃO ---

        # Executar o script original com subprocess
        # Agora o comando pode encontrar o script porque ele está no diretório de trabalho (cwd)
        command = ["python", "doc_pdf.py"]
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=temp_path  # O diretório de trabalho continua sendo o temp_path
        )
        

        # Enviar entrada (a opção escolhida) ao script
        stdout_buffer = io.StringIO()
        process.stdin.write(opcoes[opcao_escolhida] + "\n")
        process.stdin.flush()

        # Capturar saída em tempo real
        progress_placeholder = st.empty()
        output_placeholder = st.empty()

        # Capturar saída em tempo real DENTRO DE UM EXPANDER
        with st.expander("📜 Ver logs de execução em tempo real..."):
            # 1. Crie o placeholder para a caixa de texto FORA do loop
            log_text_area = st.empty()
            
            while True:
                line = process.stdout.readline()
                if not line:
                    break
                stdout_buffer.write(line)
                log_text_area.text_area("Log:", value=stdout_buffer.getvalue(), height=300, key="log_output")
        
        process.wait()
        # O placeholder de progresso agora fica fora do expander, para ser sempre visível
        progress_placeholder.success("✅ Processo concluído!")

        # Procurar arquivos de saída (PDF ou ZIP)
        outputs = list(temp_path.glob("*.pdf")) + list(temp_path.glob("*.zip"))
        if outputs:
            st.success("Arquivos gerados com sucesso! Baixe abaixo:")
            for out in outputs:
                with open(out, "rb") as f:
                    st.download_button(
                        label=f"📥 Baixar {out.name}",
                        data=f,
                        file_name=out.name
                    )
        else:
            st.warning("Nenhum arquivo final encontrado. Verifique os logs acima.")
        with st.expander("🔍 Conteúdo do diretório de processamento (para depuração)"):
            if temp_path.exists():
                # Lista todos os arquivos e pastas dentro do diretório temporário
                st.write([str(p.relative_to(temp_path)) for p in temp_path.rglob("*")])
            else:
                st.write("Diretório temporário não encontrado ou já foi removido.")

        temp_dir.cleanup()
