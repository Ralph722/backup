from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import json
import os
import tempfile
import firebase_admin
from firebase_admin import credentials, firestore, db as rt_db
from datetime import datetime

# Initialize FastAPI
app = FastAPI()

# Add CORS middleware to allow Flutter to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Firebase Admin SDK
cred = credentials.Certificate("firebase-adminsdk.json")

# Try to initialize Firestore
try:
    firebase_admin.initialize_app(cred)
    db_firestore = firestore.client()
    firestore_available = True
    print("Firestore initialized successfully!")
except Exception as e:
    print(f"Firestore init error: {e}")
    firestore_available = False

# Root route
@app.get("/")
async def root():
    return {"message": "Firebase Backup Server is Running"}

# ========== BACKUP FIRESTORE DATABASE ==========
@app.get("/backup/firestore")
async def backup_firestore():
    """Backup entire Firestore database to JSON file"""
    
    if not firestore_available:
        raise HTTPException(status_code=500, detail="Firestore not initialized")
    
    try:
        # Get all collections in Firestore
        collections = db_firestore.collections()
        
        backup_data = {}
        
        for collection in collections:
            collection_name = collection.id
            docs = collection.stream()
            backup_data[collection_name] = []
            
            for doc in docs:
                doc_data = doc.to_dict()
                doc_data['_document_id'] = doc.id
                backup_data[collection_name].append(doc_data)
        
        # Create backup file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"firestore_backup_{timestamp}.json"
        
        # Save to temp directory
        temp_dir = tempfile.gettempdir()
        backup_path = os.path.join(temp_dir, backup_filename)
        
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, default=str)
        
        # Serve file for download
        return FileResponse(
            path=backup_path,
            filename=backup_filename,
            media_type="application/json"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")

# ========== BACKUP SPECIFIC COLLECTION ==========
@app.get("/backup/firestore/{collection_name}")
async def backup_collection(collection_name: str):
    """Backup a specific Firestore collection"""
    
    if not firestore_available:
        raise HTTPException(status_code=500, detail="Firestore not initialized")
    
    try:
        docs = db_firestore.collection(collection_name).stream()
        
        backup_data = []
        for doc in docs:
            doc_data = doc.to_dict()
            doc_data['_document_id'] = doc.id
            backup_data.append(doc_data)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"{collection_name}_backup_{timestamp}.json"
        
        temp_dir = tempfile.gettempdir()
        backup_path = os.path.join(temp_dir, backup_filename)
        
        with open(backup_path, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, default=str)
        
        return FileResponse(
            path=backup_path,
            filename=backup_filename,
            media_type="application/json"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Backup failed: {str(e)}")

# To run: uvicorn main:app --reload