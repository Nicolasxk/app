import os
import sys
import subprocess
import time
import shutil
import glob
import zipfile

try:
    from google.colab import files
except ImportError:
    print("WARNING: 'google.colab' not found. Assuming not running in Colab. File upload/download functionality will be limited.")
    class MockFiles:
        def upload(self):
            print("Mock upload: No files uploaded locally.")
            return {}
        def download(self, filename):
            print(f"Mock download: Downloaded {filename} locally.")
            # Para ambiente local, podemos simular a criação do arquivo para teste
            with open(filename, 'w') as f:
                f.write("mock content")
    files = MockFiles()

# --- Funções de Inicialização e Instalação ---
def initialize_app():
    print("Iniciando app, isso pode levar alguns minutos para instalar as dependências necessárias...")
    print("-" * 50)

    # A instalação do LibreOffice agora é feita pelo packages.txt do Streamlit

    try:
        print("Instalando biblioteca 'pypdf' para manipulação de PDF...")
        subprocess.run(['pip', 'install', 'pypdf'], check=True, capture_output=True, text=True)
        print("pypdf instalado com sucesso.")
    except subprocess.CalledProcessError as e:
        print(f"ERRO durante a instalação do pypdf: {e.stderr}")
        print("Por favor, verifique a conexão com a internet ou tente novamente.")
        sys.exit(1) # Sai do script se a instalação falhar

    # Importações após a instalação para garantir que as libs estejam disponíveis
    from pypdf import PdfWriter, PdfReader
        print("-" * 50)
        print("Configuração inicial concluída. Iniciando...")
    return PdfWriter, PdfReader # Retorna as classes necessárias
        print("Instalando biblioteca 'pypdf' para manipulação de PDF...")
        subprocess.run(['pip', 'install', 'pypdf'], check=True, capture_output=True, text=True)
        print("pypdf instalado com sucesso.")
    except subprocess.CalledProcessError as e:
        print(f"ERRO durante a instalação do pypdf: {e.stderr}")
        print("Por favor, verifique a conexão com a internet ou tente novamente.")
        sys.exit(1) # Sai do script se a instalação falhar

    # Importações após a instalação para garantir que as libs estejam disponíveis
    from pypdf import PdfWriter, PdfReader
    print("-" * 50)
    print("Configuração inicial concluída. Iniciando...")
    return PdfWriter, PdfReader # Retorna as classes necessárias

# ---FUNÇÃO PARA REMOVER PÁGINAS EM BRANCO ---
def remove_blank_pages(pdf_path):
    """
    Remove páginas que são consideradas em branco de um arquivo PDF.
    Uma página é considerada em branco se tiver um conteúdo de texto mínimo.
    Retorna True se o PDF foi modificado, False caso contrário.
    """
    try:

        from pypdf import PdfReader, PdfWriter

        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        modified = False

        for i, page in enumerate(reader.pages):
            text = page.extract_text(0.1) # Extrai texto com um limite de decodificação

            if text is not None and len(text.strip()) > 10: # Ajuste o limite conforme necessário
                writer.add_page(page)
            else:

                try:

                    pass
                except Exception:
                    pass

                print(f"  Página {i+1} de '{os.path.basename(pdf_path)}' parece estar em branco e será removida.")
                modified = True

        if modified:
            with open(pdf_path, "wb") as output_pdf:
                writer.write(output_pdf)
            print(f"  '{os.path.basename(pdf_path)}' modificado: páginas em branco removidas.")
            return True
        else:
            # print(f"  '{os.path.basename(pdf_path)}': nenhuma página em branco encontrada.")
            return False

    except Exception as e:
        print(f"ERRO ao remover páginas em branco de '{os.path.basename(pdf_path)}': {e}")
        return False


# --- Funções Auxiliares ---

def convert_word_to_pdf_robustly(word_files_list, input_upload_dir, output_pdf_dir): # Remove PdfWriter_cls
    """
    Converte uma lista de arquivos Word para PDF de forma robusta (lote + individual se falhar).
    Retorna uma lista dos caminhos dos PDFs convertidos com sucesso.
    """
    converted_individual_pdfs = []
    initial_failed_files = []

    current_dir = os.getcwd()
    os.chdir(input_upload_dir) # Muda para o diretório temporário de uploads

    print(f"\nTentativa 1/2: Conversão em lote para {len(word_files_list)} arquivos.")
    files_to_convert_cmd_list = glob.glob("*.doc") + glob.glob("*.docx") + glob.glob("*.word")

    if files_to_convert_cmd_list:
        absolute_output_pdf_dir = os.path.abspath(os.path.join(current_dir, output_pdf_dir))

        try:
            print("Executando comando soffice em lote...")
            result = subprocess.run(
                ['soffice', '--headless', '--convert-to', 'pdf', '--outdir', absolute_output_pdf_dir] + files_to_convert_cmd_list,
                capture_output=True, text=True, check=False, timeout=600
            )
            # print("Saída do SOFFICE (stdout):\n", result.stdout) # depuração
            # print("Saída de Erro do SOFFICE (stderr):\n", result.stderr) # depuração

            if result.returncode != 0:
                print(f"AVISO: O comando soffice em lote retornou um código de erro {result.returncode}. Verifique logs se necessário.")

        except subprocess.TimeoutExpired:
            print(f"AVISO: A conversão em lote excedeu o tempo limite (10 minutos).")
        except Exception as e:
            print(f"ERRO ao executar o comando soffice em lote: {e}")
    else:
        print("Nenhum arquivo Word para converter no diretório temporário.")

    os.chdir(current_dir) # Retorna ao diretório original para verificar os arquivos

    print("\nVerificando arquivos convertidos após a tentativa em lote...")
    for f_name in word_files_list:
        base_name = os.path.splitext(f_name)[0]
        pdf_name = base_name + ".pdf"
        output_pdf_path = os.path.join(output_pdf_dir, pdf_name)
        if os.path.exists(output_pdf_path):
            converted_individual_pdfs.append(output_pdf_path)
        else:
            initial_failed_files.append(f_name)

    if initial_failed_files:
        print(f"{len(word_files_list) - len(initial_failed_files)} arquivos convertidos no lote. {len(initial_failed_files)} falharam na 1ª tentativa.")
        print("Arquivos que falharam na conversão em lote:")
        for f in initial_failed_files:
            print(f"  - {f}")

        print("\nTentativa 2/2: Convertendo individualmente os arquivos que falharam...")
        for failed_file in initial_failed_files:
            base_name = os.path.splitext(failed_file)[0]
            pdf_name = base_name + ".pdf"
            output_pdf_path = os.path.join(output_pdf_dir, pdf_name)

            source_file_path = os.path.join(input_upload_dir, failed_file)

            if not os.path.exists(source_file_path):
                print(f"  AVISO: Arquivo original {failed_file} não encontrado para conversão individual.")
                continue

            print(f"  Tentando converter {failed_file} individualmente...")
            try:
                absolute_output_pdf_dir = os.path.abspath(os.path.join(current_dir, output_pdf_dir))
                individual_result = subprocess.run(
                    ['soffice', '--headless', '--convert-to', 'pdf', '--outdir', absolute_output_pdf_dir, source_file_path],
                    capture_output=True, text=True, check=False, timeout=60
                )
                if os.path.exists(output_pdf_path):
                    converted_individual_pdfs.append(output_pdf_path)
                    print(f"    --> SUCESSO: {failed_file} convertido individualmente.")
                else:
                    print(f"    --> FALHA: {failed_file} NÃO foi convertido individualmente.")
                    # print("      stdout:", individual_result.stdout.strip()) # depuração
                    # print("      stderr:", individual_result.stderr.strip()) # depuração
            except subprocess.TimeoutExpired:
                print(f"    --> FALHA: {failed_file} excedeu o tempo limite (60s) na conversão individual.")
            except Exception as e:
                print(f"    --> ERRO CRÍTICO ao converter {failed_file} individualmente: {e}")
            time.sleep(1)

    return converted_individual_pdfs, initial_failed_files

def get_word_files_from_upload():
    print("Por favor, faça o upload dos seus arquivos .doc, .docx ou .word:")
    uploaded = files.upload()
    word_files = [f for f in uploaded.keys() if f.endswith(('.doc', '.docx', '.word'))]
    return word_files, uploaded

def get_pdf_files_from_upload():
    print("Por favor, faça o upload dos seus arquivos PDF (ou garanta que estejam no diretório atual):")
    uploaded = files.upload()
    pdf_files = [f for f in uploaded.keys() if f.endswith('.pdf')]
    return pdf_files, uploaded

# --- Lógica Principal do Script ---
def main():
    PdfWriter_cls, PdfReader_cls = initialize_app() # Chama a função de inicialização e recebe ambas as classes

    print("\nBem-vindo ao conversor/compilador de documentos!")

    choice = ''
    while choice not in ['1', '2', '3', '4']:
        print("\nEscolha uma opção:")
        print("1. Converter Word para PDFs Individuais e Compactar (ZIP)")
        print("2. Converter Word para PDFs e Unir em um Único PDF")
        print("3. Apenas Unir PDFs Existentes (fazer upload ou usar do ambiente)")
        print("4. Apenas Converter Word para PDFs Individuais (sem unir ou compactar)")
        choice = input("Digite o número da sua escolha (1-4): ")

    temp_upload_dir = "temp_word_uploads"
    temp_pdf_dir = "temp_pdfs_individuais"
    converted_pdfs_list = []
    final_failed_files = []
    all_original_word_files = []

    if choice in ['1', '2', '4']: # Opções que envolvem conversão de Word
        all_original_word_files, uploaded_word_files_dict = get_word_files_from_upload()
        if not all_original_word_files:
            print("Nenhum arquivo Word válido foi carregado. Saindo.")
            return

        os.makedirs(temp_upload_dir, exist_ok=True)
        for filename in uploaded_word_files_dict.keys():
            if filename in all_original_word_files and os.path.exists(filename):
                os.rename(filename, os.path.join(temp_upload_dir, filename))

        os.makedirs(temp_pdf_dir, exist_ok=True)
        converted_pdfs_list, initial_failed_files = convert_word_to_pdf_robustly(
            all_original_word_files, temp_upload_dir, temp_pdf_dir # Remove PdfWriter_cls
        )
        final_failed_files = [f for f in all_original_word_files if os.path.join(temp_pdf_dir, os.path.splitext(f)[0] + ".pdf") not in converted_pdfs_list]

    elif choice == '3': # Apenas Unir PDFs Existentes
        all_original_pdf_files, uploaded_pdf_files_dict = get_pdf_files_from_upload()
        if not all_original_pdf_files:
            print("Nenhum arquivo PDF válido foi carregado ou encontrado. Saindo.")
            return

        os.makedirs(temp_pdf_dir, exist_ok=True)
        for filename in uploaded_pdf_files_dict.keys():
             if filename in all_original_pdf_files and os.path.exists(filename):
                 os.rename(filename, os.path.join(temp_pdf_dir, filename))

        converted_pdfs_list = [os.path.join(temp_pdf_dir, f) for f in all_original_pdf_files]
        print(f"Detectados {len(converted_pdfs_list)} PDFs para unir.")

    # --- PÓS-PROCESSAMENTO: REMOVER PÁGINAS EM BRANCO DE CADA PDF INDIVIDUAL ---
    if converted_pdfs_list:
        print("\nVerificando e removendo páginas em branco dos PDFs convertidos/existentes...")
        pdfs_to_process = list(converted_pdfs_list) # Crie uma cópia para iterar
        converted_pdfs_list = [] # Limpe a lista para adicionar apenas os PDFs "limpos"
        for pdf_file in pdfs_to_process:
            print(f"Processando '{os.path.basename(pdf_file)}' para páginas em branco...")
            remove_blank_pages(pdf_file) # Chama a nova função
            converted_pdfs_list.append(pdf_file) # Adiciona de volta à lista (modificado ou não)

    # --- Processamento de Saída com base na Escolha ---

    if converted_pdfs_list:
        print("\n--- Relatório Final ---")
        print(f"{len(converted_pdfs_list)} PDFs prontos para processamento.")
        if final_failed_files:
            print(f"ATENÇÃO: {len(final_failed_files)} arquivos Word falharam na conversão:")
            for f in final_failed_files:
                print(f"  - {f}")

        if choice == '1': # Converter e Compactar
            zip_filename = "documentos_convertidos.zip"
            print(f"\nCompactando {len(converted_pdfs_list)} PDFs em '{zip_filename}'...")
            with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zf:
                for pdf_file in converted_pdfs_list:
                    zf.write(pdf_file, os.path.basename(pdf_file))
            print(f"Arquivos PDF compactados com sucesso em '{zip_filename}'")
            files.download(zip_filename)
            print(f"Download de '{zip_filename}' iniciado.")

        elif choice == '2' or choice == '3': # Converter e Unir OU Apenas Unir
            consolidated_pdf_filename = "documentos_unidos.pdf"
            print(f"\nUnindo os {len(converted_pdfs_list)} PDFs em '{consolidated_pdf_filename}'...")
            merger = PdfWriter_cls() # Usa a classe PdfWriter retornada pela inicialização
            for pdf_file_path in sorted(converted_pdfs_list):
                try:
                    merger.append(pdf_file_path)
                except Exception as e:
                    print(f"AVISO: Não foi possível adicionar {os.path.basename(pdf_file_path)} ao PDF consolidado: {e}")

            with open(consolidated_pdf_filename, "wb") as output_file:
                merger.write(output_file)
            merger.close()
            print(f"PDF consolidado '{consolidated_pdf_filename}' criado com sucesso!")
            files.download(consolidated_pdf_filename)
            print(f"Download de '{consolidated_pdf_filename}' iniciado.")

        elif choice == '4': # Apenas Converter (arquivos individuais)
            print(f"\nDownload dos {len(converted_pdfs_list)} PDFs individuais...")
            for pdf_file in converted_pdfs_list:
                try:
                    files.download(pdf_file)
                    print(f"  Download de {os.path.basename(pdf_file)} concluído.")
                except Exception as e:
                    print(f"  ERRO ao baixar {os.path.basename(pdf_file)}: {e}")
            print("\nTodos os downloads solicitados foram iniciados.")

    else:
        print("\nNenhum PDF processado ou disponível para a operação selecionada.")
        if choice in ['1', '2', '4'] and all_original_word_files:
             print(f"Todos os {len(all_original_word_files)} arquivos Word falharam na conversão.")

    # --- Limpeza ---
    print("\nRealizando limpeza de arquivos temporários...")
    if os.path.exists(temp_upload_dir):
        shutil.rmtree(temp_upload_dir)
        print(f"Diretório temporário de uploads '{temp_upload_dir}' removido.")
    if os.path.exists(temp_pdf_dir):
        shutil.rmtree(temp_pdf_dir)
        print(f"Diretório temporário de PDFs '{temp_pdf_dir}' removido.")

    print("\nProcesso concluído!")

# Executa a função principal
if __name__ == "__main__":
    main()
