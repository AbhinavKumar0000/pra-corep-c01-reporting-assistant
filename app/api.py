from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from .models import AnalyzeRequest, AnalyzeResponse, CorepRow
from .rag import RAGService
import os
import io
import pandas as pd
from typing import List

router = APIRouter()

# Dependency for RAGService
# In a real app, this would be dependency injected more cleanly
def get_rag_service():
    from .main import rag_service
    if not rag_service:
        raise HTTPException(status_code=503, detail="RAG Service not initialized")
    return rag_service

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_regulatory_scenario(
    request: AnalyzeRequest,
    service: RAGService = Depends(get_rag_service)
):
    """
    Analyzes a user question and scenario against the regulatory knowledge base 
    to produce a structured COREP report.
    """
    try:
        if not request.question and not request.scenario:
            raise HTTPException(status_code=400, detail="Question or Scenario must be provided.")
            
        return service.analyze(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/export-excel")
async def export_excel(rows: List[CorepRow]):
    """
    Converts a list of COREP rows into an Excel file.
    """
    try:
        if not rows:
            raise HTTPException(status_code=400, detail="No data to export.")

        # Convert simple list of Pydantic models to list of dicts
        data = [r.dict() for r in rows]
        
        # Create DataFrame
        df = pd.DataFrame(data)
        
        # Clean up list columns (justification_rules) for Excel
        if 'justification_rules' in df.columns:
            df['justification_rules'] = df['justification_rules'].apply(lambda x: ", ".join(x) if isinstance(x, list) else str(x))

        # Rename columns for better readability
        df.rename(columns={
            'corep_row': 'Row ID',
            'description': 'Description',
            'value': 'Reporting Value',
            'justification_rules': 'Justification (Rule IDs)'
        }, inplace=True)

        # Write to buffer
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='COREP Output')
            
            # Simple formatting (auto-width) - optional
            worksheet = writer.sheets['COREP Output']
            for column_cells in worksheet.columns:
                length = max(len(str(cell.value)) for cell in column_cells)
                worksheet.column_dimensions[column_cells[0].column_letter].width = min(length + 2, 50) # Cap width

        output.seek(0)
        
        # Return as downloadable file
        headers = {
            'Content-Disposition': 'attachment; filename="corep_report.xlsx"'
        }
        return Response(content=output.getvalue(), media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers=headers)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
