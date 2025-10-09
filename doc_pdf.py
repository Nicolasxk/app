import os
import sys
import subprocess
import time
import shutil
import glob
import zipfile

# Esta classe simula a funcionalidade do Google Colab em outros ambientes
class MockFiles:
    def upload(self):
        # No ambiente do Streamlit, os arquivos já existem no diretório
        return {f: b"" for f in os.listdir('.') if f.endswith(('.doc', '.docx', '.word', '.pdf'))}
    def download(self, filename):
        # O download é tratado pelo frontend (app_streamlit.py)
        print(f"Arquivo '{filename}' pronto para download no app.")
files = MockFiles()

# --- Funções de Inicialização e Instalação ---
def initialize_app():
    # As dependências são instaladas pelos arquivos requirements.txt e packages.txt
    from pypdf import PdfWriter, PdfReader
    print("Configuração inicial concluída. Iniciando...")
    return PdfWriter, PdfReader

# ---FUNÇÃO PARA REMOVER PÁGINAS EM BRANCO ---
def remove_blank_pages(pdf_path):
    """
    Remove páginas que são consideradas em branco de um arquivo PDF.
    """
    try:
        from pypdf import PdfReader, PdfWriter
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        modified = False
        for i, page in enumerate(reader.pages):
            # CORREÇÃO FINAL: Removido o parâmetro inválido '0.1' da função
            text = page.extract_text() 
            if text is not None and len(text.strip()) > 10:
                writer.add_page(page)
            else:
                print(f"  Página {i+1} de '{os.path.basename(pdf_path)}' parece estar em branco e será removida.")
                modified = True

        if modified:
            with open(pdf_path, "wb") as output_pdf:
                writer.write(output_pdf)
            print(f"  '{os.path.basename(pdf_path)}' modificado: páginas em branco removidas.")
            return True
        return False
    except Exception as e:
        print(f"ERRO ao remover páginas em branco de '{os.path.basename(pdf_path)}': {e}")
        return False

# --- Funções Auxiliares ---
def convert_word_to_pdf_robustly(word_files_list, input_upload_dir, output_pdf_dir):
    """
    Converte uma lista de arquivos Word para PDF de forma robusta.
    """
    converted_individual_pdfs = []
    initial_failed_files = []
    current_dir = os.getcwd()
    os.chdir(input_upload_dir)

    print(f"\nTentativa 1/2: Conversão em lote para {len(word_files_list)} arquivos.")
    files_to_convert_cmd_list = glob.glob("*.doc") + glob.glob("*.docx") + glob.glob("*.word")

    if files_to_convert_cmd_list:
        absolute_output_pdf_dir = os.path.abspath(os.path.join(current_dir, output_pdf_dir))
        try:
            print("Executando comando soffice em lote...")
            subprocess.run(
                ['soffice', '--headless', '--convert-to', 'pdf', '--outdir', absolute_output_pdf_dir] + files_to_convert_cmd_list,
                capture_output=True, text=True, check=False, timeout=600
            )
        except Exception as e:
            print(f"ERRO ao executar o comando soffice em lote: {e}")
    os.chdir(current_dir)

    for f_name in word_files_list:
        base_name = os.path.splitext(f_name)[0]
        pdf_name = base_name + ".pdf"
        output_pdf_path = os.path.join(output_pdf_dir, pdf_name)
        if os.path.exists(output_pdf_path):
            converted_individual_pdfs.append(output_pdf_path)
        else:
            initial_failed_files.append(f_name)

    if initial_failed_files:
        print(f"{len(initial_failed_files)} falharam na 1ª tentativa. Tentando individualmente...")
        for failed_file in initial_failed_files:
            source_file_path = os.path.join(input_upload_dir, failed_file)
            print(f"  Tentando converter {failed_file} individualmente...")
            try:
                absolute_output_pdf_dir = os.path.abspath(os.path.join(current_dir, output_pdf_dir))
                subprocess.run(
                    ['soffice', '--headless', '--convert-to', 'pdf', '--outdir', absolute_output_pdf_dir, source_file_path],
                    capture_output=True, text=True, check=False, timeout=60
                )
                output_pdf_path = os.path.join(output_pdf_dir, os.path.splitext(failed_file)[0] + ".pdf")
                if os.path.exists(output_pdf_path):
                    converted_individual_pdfs.append(output_pdf_path)
                    print(f"    --> SUCESSO: {failed_file} convertido.")
                else:
                    print(f"    --> FALHA: {failed_file} NÃO foi convertido.")
            except Exception as e:
                print(f"    --> ERRO CRÍTICO ao converter {failed_file}: {e}")
    return converted_individual_pdfs

# --- Lógica Principal do Script ---
def main():
    PdfWriter_cls, PdfReader_cls = initialize_app()
    print("\nBem-vindo ao conversor/compilador de documentos!")
    
    choice = input() # Lê a escolha enviada pelo Streamlit
    output_filename = ""
    if choice in ["1", "2", "3"]:
        output_filename = input() # Lê o nome do arquivo enviado pelo Streamlit

    temp_upload_dir = "." # Os arquivos já estão no diretório de trabalho
    temp_pdf_dir = "temp_pdfs_individuais"
    os.makedirs(temp_pdf_dir, exist_ok=True)
    
    converted_pdfs_list = []
    
    if choice in ['1', '2', '4']:
        all_original_word_files = [f for f in os.listdir(temp_upload_dir) if f.endswith(('.doc', '.docx', '.word'))]
        if not all_original_word_files:
            print("Nenhum arquivo Word válido foi carregado. Saindo.")
            return
        converted_pdfs_list = convert_word_to_pdf_robustly(all_original_word_files, temp_upload_dir, temp_pdf_dir)

    elif choice == '3':
        all_original_pdf_files = [f for f in os.listdir(temp_upload_dir) if f.endswith('.pdf')]
        if not all_original_pdf_files:
            print("Nenhum arquivo PDF válido foi carregado ou encontrado. Saindo.")
            return
        # Copia os PDFs para o diretório temporário para processamento
        for pdf in all_original_pdf_files:
            shutil.copy(os.path.join(temp_upload_dir, pdf), temp_pdf_dir)
        converted_pdfs_list = [os.path.join(temp_pdf_dir, f) for f in all_original_pdf_files]
        print(f"Detectados {len(converted_pdfs_list)} PDFs para unir.")

    if converted_pdfs_list:
        print("\nVerificando e removendo páginas em branco...")
        pdfs_in_temp = [os.path.join(temp_pdf_dir, os.path.basename(f)) for f in converted_pdfs_list]
        for pdf_file in pdfs_in_temp:
             if os.path.exists(pdf_file):
                remove_blank_pages(pdf_file)

    if converted_pdfs_list:
        pdfs_in_temp = [os.path.join(temp_pdf_dir, os.path.basename(f)) for f in converted_pdfs_list if os.path.exists(os.path.join(temp_pdf_dir, os.path.basename(f)))]
        
        if not pdfs_in_temp:
            print("\nNenhum PDF válido restante após o processamento.")
            return

        print("\n--- Relatório Final ---")
        if choice == '1':
            print(f"\nCompactando PDFs em '{output_filename}'...")
            with zipfile.ZipFile(output_filename, 'w', zipfile.ZIP_DEFLATED) as zf:
                for pdf_file in pdfs_in_temp:
                    zf.write(pdf_file, os.path.basename(pdf_file))
            files.download(output_filename)

        elif choice == '2' or choice == '3':
            print(f"\nUnindo os PDFs em '{output_filename}'...")
            merger = PdfWriter_cls()
            for pdf_file_path in sorted(pdfs_in_temp):
                merger.append(pdf_file_path)
            with open(output_filename, "wb") as output_file:
                merger.write(output_file)
            merger.close()
            files.download(output_filename)

        elif choice == '4':
            print(f"\nConversão para PDFs individuais concluída.")

    else:
        print("\nNenhum PDF processado ou disponível para a operação selecionada.")
    
    print("\nProcesso concluído!")

if __name__ == "__main__":
    main()

