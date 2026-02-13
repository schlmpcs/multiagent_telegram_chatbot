import os
from typing import List
from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader, CSVLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from backend.utils.logging_utils import setup_logger
import pandas as pd

logger = setup_logger(__name__)

def load_documents(directory: str) -> List[Document]:
    documents = []
    if not os.path.exists(directory):
        logger.warning(f"Directory {directory} does not exist.")
        return []

    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)
        try:
            if filename.endswith(".pdf"):
                loader = PyPDFLoader(file_path)
                documents.extend(loader.load())
            elif filename.endswith(".txt"):
                # Explicitly enforce UTF-8 for multilingual support
                loader = TextLoader(file_path, encoding="utf-8", autodetect_encoding=True)
                documents.extend(loader.load())
            elif filename.endswith(".docx"):
                loader = Docx2txtLoader(file_path)
                documents.extend(loader.load())
            elif filename.endswith(".csv"):
                loader = CSVLoader(file_path)
                documents.extend(loader.load())
            elif filename.endswith(".xlsx"):
                # Use pandas for Excel to avoid heavy 'unstructured' dependency
                df = pd.read_excel(file_path)
                # Convert dataframe to string representation
                text_content = df.to_string(index=False)
                # Create a single document for the sheet (or row by row if needed, but sheet is usually fine for small files)
                # For better RAG, creating one doc per row might be better, but let's start with whole sheet text
                # Actually, row by row is better for retrieval.
                for _, row in df.iterrows():
                    content = " ".join([f"{col}: {val}" for col, val in row.items() if pd.notna(val)])
                    doc = Document(page_content=content, metadata={"source": filename, "row": _})
                    documents.append(doc)
            elif filename.endswith(".mpp"):
                try:
                    import aspose.tasks as tasks
                    # Load the project file
                    project = tasks.Project(file_path)
                    
                    # Extract useful information from the project
                    text_content = []
                    text_content.append(f"Project: {filename}")
                    
                    # Iterate through all tasks
                    for task in project.root_task.select_all_child_tasks():
                        task_info = f"Task: {task.name}"
                        if task.start:
                            task_info += f", Start: {task.start}"
                        if task.finish:
                            task_info += f", Finish: {task.finish}"
                        if task.percent_complete:
                            task_info += f", Progress: {task.percent_complete}%"
                        if task.notes_text:
                            task_info += f", Notes: {task.notes_text}"
                            
                        # Add resource assignments if needed
                        assignments = []
                        for assignment in task.assignments:
                            if assignment.resource:
                                assignments.append(assignment.resource.name)
                        if assignments:
                            task_info += f", Resources: {', '.join(assignments)}"
                            
                        text_content.append(task_info)
                        
                    full_text = "\n".join(text_content)
                    doc = Document(page_content=full_text, metadata={"source": filename})
                    documents.append(doc)
                    
                except ImportError:
                    logger.warning("aspose-tasks library not found. Please install it to process .mpp files (note: may not support Python 3.14+ yet).")
                except Exception as e:
                    logger.error(f"Error processing .mpp file {filename}: {e}")

            else:
                logger.info(f"Skipping unsupported file: {filename}")
        except Exception as e:
            logger.error(f"Error loading {filename}: {e}")
            
    return documents

def split_documents(documents: List[Document], chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Document]:
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
    )
    return text_splitter.split_documents(documents)
