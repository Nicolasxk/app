import os
import sys
import subprocess
import time
import shutil
import glob
import zipfile
from pathlib import Path

# --- FUNÇÕES DE INICIALIZAÇÃO E SUPORTE ---

def initialize_app():
    """Prepara as classes necessárias para manipulação de PDF."""
    try:
        from pypdf import PdfWriter, PdfReader
        print("Módulos de PDF carregados com sucesso.")
        return PdfWriter, PdfReader
    except ImportError:
        print("ERRO CRÍTICO: A biblioteca 'pypdf' não foi encontrada. Verifique o arquivo requirements.txt.")
        sys.exit(1)

# --- FUNÇÕES PRINCIPAIS DE PROCESSAMENTO ---

def remove_blank_pages(pdf_path):
    """
    Remove páginas consideradas em branco de um arquivo PDF.
    Retorna True se o arquivo foi modificado, False caso contrário.
    """
    try:
        from pypdf import PdfReader, PdfWriter
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        modified = False

        if not reader.pages:
            return False # Arquivo já está vazio

        for i, page in enumerate(reader.pages):
            # Extrai o texto da página. Se for muito pouco, considera em branco.
            text = page.extract_text()
            if text and len(text.strip()) > 20:
                writer.add_page(page)
            else:
                print(f"  - Página {i+1} de '{os.path.basename(pdf_path)}' parece estar em branco e será removida.")
                modified = True

        # Se todas as páginas foram removidas, o arquivo ficará vazio.
        if len(writer.pages) == 0:
            os.remove(pdf_path) # Remove o arquivo PDF que ficou vazio
            print(f"AVISO: O arquivo '{os.path.basename(pdf_path)}' ficou com 0 páginas após a limpeza e será descartado.")
            return True # Retorna True pois foi modificado (removido)

        if modified:
            with open(pdf_path, "wb") as output_pdf:
                writer.write(output_pdf)
            print(f"  - '{os.path.basename(pdf_path)}' foi modificado: páginas em branco removidas.")
        
        return modified

    except Exception as e:
        print(f"ERRO ao remover páginas em branco de '{os.path.basename(pdf_path)}': {e}")
        return False

def convert_word_to_pdf_robustly(word_files_list, input_dir, output_dir):
    """
    Converte uma lista de arquivos Word para PDF de forma robusta.
    Retorna a lista de PDFs convertidos com sucesso e a lista de arquivos que falharam.
    """
    converted_pdfs = []
    failed_files = []
    
    # Tentativa 1: Conversão em lote (mais rápida)
    print("\n--- Iniciando conversão de Word para PDF ---")
    print(f"Tentativa 1/2: Conversão em lote para {len(word_files_list)} arquivos...")
    try:
        subprocess.run(
            ['soffice', '--headless', '--convert-to', 'pdf', '--outdir', output_dir] + word_files_list,
            capture_output=True, text=True, check=False, timeout=600
        )
    except Exception as e:
        print(f"ERRO GERAL durante a conversão em lote: {e}")

    # Verifica quais arquivos foram convertidos e quais falharam
    files_to_retry = []
    for f_name in word_files_list:
        base_name = os.path.splitext(f_name)[0]
        pdf_path = os.path.join(output_dir, base_name + ".pdf")
        if os.path.exists(pdf_path):
            converted_pdfs.append(pdf_path)
        else:
            files_to_retry.append(f_name)
    
    # Tentativa 2: Conversão individual para os que falharam
    if files_to_retry:
        print(f"\nTentativa 2/2: Convertendo individualmente os {len(files_to_retry)} arquivos que falharam...")
        for failed_file in files_to_retry:
            print(f"  - Tentando converter '{failed_file}'...")
            try:
                subprocess.run(
                    ['soffice', '--headless', '--convert-to', 'pdf', '--outdir', output_dir, os.path.join(input_dir, failed_file)],
                    capture_output=True, text=True, check=False, timeout=120
                )
                base_name = os.path.splitext(failed_file)[0]
                pdf_path = os.path.join(output_dir, base_name + ".pdf")
                if os.path.exists(pdf_path):
                    converted_pdfs.append(pdf_path)
                    print(f"    --> SUCESSO!")
                else:
                    failed_files.append(failed_file)
                    print(f"    --> FALHA.")
            except Exception as e:
                failed_files.append(failed_file)
                print(f"    --> ERRO CRÍTICO: {e}")

    return converted_pdfs, failed_files

# --- LÓGICA PRINCIPAL ---

def main():
    PdfWriter_cls, PdfReader_cls = initialize_app()

    # Lê as escolhas do usuário enviadas pelo app_streamlit.py
    choice = input()
    output_filename = ""
    if choice in ["1", "2", "3"]:
        output_filename = input()
        
    temp_pdf_dir = "temp_pdfs_individuais"
    os.makedirs(temp_pdf_dir, exist_ok=True)
    
    all_input_files = [f for f in os.listdir('.') if os.path.isfile(f)]
    converted_pdfs_list = []
    final_failed_files = []

    # --- BLOCO DE CONVERSÃO ---
    if choice in ['1', '2', '4']:
        word_files = [f for f in all_input_files if f.endswith(('.doc', '.docx'))]
        if not word_files:
            print("Nenhum arquivo Word válido encontrado para processar.")
        else:
            converted_pdfs_list, final_failed_files = convert_word_to_pdf_robustly(word_files, '.', temp_pdf_dir)
    
    # --- BLOCO PARA UNIR PDFs EXISTENTES ---
    elif choice == '3':
        pdf_files = [f for f in all_input_files if f.endswith('.pdf')]
        if not pdf_files:
            print("Nenhum arquivo PDF encontrado para unir.")
        else:
            # Move os PDFs para o diretório temporário para processamento uniforme
            for pdf in pdf_files:
                shutil.move(pdf, os.path.join(temp_pdf_dir, pdf))
            converted_pdfs_list = [os.path.join(temp_pdf_dir, f) for f in pdf_files]

    # --- PÓS-PROCESSAMENTO ---
    if converted_pdfs_list:
        print("\n--- Iniciando pós-processamento (limpeza de páginas) ---")
        processed_pdfs = []
        for pdf_file in converted_pdfs_list:
            if os.path.exists(pdf_file): # Verifica se o arquivo não foi removido por estar vazio
                remove_blank_pages(pdf_file)
                if os.path.exists(pdf_file): # Verifica novamente após a limpeza
                    processed_pdfs.append(pdf_file)
        converted_pdfs_list = processed_pdfs

    # --- GERAÇÃO DOS ARQUIVOS FINAIS ---
    print("\n--- Gerando arquivos de saída ---")
    if choice == '1': # Compactar em ZIP
        with zipfile.ZipFile(output_filename, 'w', zipfile.ZIP_DEFLATED) as zf:
            for pdf_file in converted_pdfs_list:
                zf.write(pdf_file, os.path.basename(pdf_file))
        print(f"Arquivo '{output_filename}' criado com sucesso.")

    elif choice == '2' or choice == '3': # Unir em um PDF
        merger = PdfWriter_cls()
        for pdf_file_path in sorted(converted_pdfs_list):
            try:
                merger.append(pdf_file_path)
            except Exception as e:
                print(f"AVISO: Não foi possível adicionar '{os.path.basename(pdf_file_path)}': {e}")
        with open(output_filename, "wb") as output_file:
            merger.write(output_file)
        print(f"Arquivo '{output_filename}' criado com sucesso.")
    
    # --- RELATÓRIOS FINAIS PARA O LOG ---
    if final_failed_files:
        print("\n--- RELATÓRIO DE FALHAS DE CONVERSÃO ---")
        for f in final_failed_files:
            print(f"  - {f}")
        print("-----------------------------------------")

    print("\nProcesso concluído no backend.")

if __name__ == "__main__":
    main()

