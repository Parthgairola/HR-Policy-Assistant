from fastapi import FastAPI , UploadFile , File , HTTPException
from src.main import document_ingestion
from src.main import document_retrieval

# Initialize FastAPI application
app = FastAPI()


# Health check endpoint
@app.get("/")
def home():
    return {"message" : "FastAPI is running"}


# Document ingestion endpoint
@app.post("/ingest")
def ingest(file : UploadFile = File(...)):

    # Get the uploaded filename
    pdf_path = file.filename

    # Allow only PDF files
    if not pdf_path.lower().endswith(".pdf"):
        raise HTTPException(400 , "Only PDFS are allowed")

    try:
        # Save the PDF locally on the server
        with open(pdf_path , "wb") as f:
            f.write(file.file.read())

        # Process and ingest the document
        result = document_ingestion(pdf_path)

        # Return ingestion status
        return {"message": result or "PDF ingested successfully"}

    # Handle ingestion errors
    except Exception:
        raise HTTPException(500 , "Ingestion failed")


# Document retrieval endpoint
@app.post("/retrieve")
def retrieve(user_query : str):

    try:
        # Retrieve relevant context and generate an answer
        result = document_retrieval(user_query)

        # Return the generated answer
        return result

    # Handle retrieval errors
    except Exception:
        raise HTTPException(500,"Retrieval failed")