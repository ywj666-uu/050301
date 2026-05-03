from typing import Any
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from app.services.ocr_service import ocr_service
from app.api.deps import get_current_user
from app.db.models import User

router = APIRouter(prefix="/ocr", tags=["OCR识别"])


@router.post("/recognize-book")
async def recognize_book(
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
) -> Any:
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请上传图片文件"
        )
    
    try:
        image_data = await image.read()
        
        ocr_result = await ocr_service.recognize_book_from_image(image_data)
        
        return {
            "success": ocr_result.confidence >= 0.5,
            "confidence": ocr_result.confidence,
            "data": {
                "title": ocr_result.title,
                "isbn": ocr_result.isbn,
                "edition": ocr_result.edition,
                "author": ocr_result.author,
                "publisher": ocr_result.publisher
            }
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OCR识别失败: {str(e)}"
        )


@router.post("/recognize-isbn")
async def recognize_isbn(
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
) -> Any:
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请上传图片文件"
        )
    
    try:
        image_data = await image.read()
        
        ocr_result = await ocr_service.recognize_book_from_image(image_data)
        
        isbn = ocr_result.isbn
        
        if not isbn:
            return {
                "success": False,
                "message": "未能识别到ISBN，请确保图片中包含清晰的ISBN条码或文字",
                "confidence": ocr_result.confidence
            }
        
        return {
            "success": True,
            "isbn": isbn,
            "confidence": ocr_result.confidence,
            "isbn_format": "ISBN-13" if len(isbn) == 13 else "ISBN-10"
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ISBN识别失败: {str(e)}"
        )


@router.post("/batch-recognize")
async def batch_recognize(
    images: list[UploadFile] = File(...),
    current_user: User = Depends(get_current_user)
) -> Any:
    if len(images) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请至少上传一张图片"
        )
    
    if len(images) > 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="最多支持批量处理5张图片"
        )
    
    results = []
    
    for image in images:
        try:
            image_data = await image.read()
            ocr_result = await ocr_service.recognize_book_from_image(image_data)
            
            results.append({
                "filename": image.filename,
                "success": ocr_result.confidence >= 0.5,
                "confidence": ocr_result.confidence,
                "data": {
                    "title": ocr_result.title,
                    "isbn": ocr_result.isbn,
                    "edition": ocr_result.edition,
                    "author": ocr_result.author,
                    "publisher": ocr_result.publisher
                }
            })
        except Exception as e:
            results.append({
                "filename": image.filename,
                "success": False,
                "error": str(e)
            })
    
    return {
        "total": len(images),
        "success_count": sum(1 for r in results if r.get("success", False)),
        "results": results
    }
