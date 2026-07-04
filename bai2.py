from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI()

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]

class AssetPayload(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int = Field(ge=0)
    status: str

class AllocationPayload(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(gt=0)
    start_date: str
    duration_months: int = Field(gt=0)

@app.post('/assets', status_code=status.HTTP_201_CREATED)
def create_asset(asset_id: int, payload: AssetPayload):
    
    valid_statuses = ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]
    if payload.status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")

    for asset in assets:
        if asset['serial_number'] == payload.serial_number:
            raise HTTPException(status_code=400, detail="Serial number đã tồn tại trong hệ thống")
            
    asset_data = {
        'id': asset_id,
        'serial_number': payload.serial_number,
        'model': payload.model,
        'stock_available': payload.stock_available,
        'status': payload.status
    }
    assets.append(asset_data)
    
    return {
        'message': 'Khai báo tài sản thiết bị thành công',
        'data': asset_data
    }

@app.get('/assets')
def get_assets(keyword: str = None, status_query: str = None, min_stock: int = None):
    filter_assets = []
    
    for asset in assets:
        if keyword:
            kw = keyword.lower()
            if kw not in asset['serial_number'].lower() and kw not in asset['model'].lower():
                continue
                
        if status_query and asset['status'] != status_query:
            continue
            
        if min_stock is not None and asset['stock_available'] < min_stock:
            continue
            
        filter_assets.append(asset)
        
    if filter_assets:
        return {
            'message': 'Lấy danh mục tài sản thành công',
            'data': filter_assets
        }
        
    return {
        'message': 'Không tìm thấy thiết bị phù hợp',
        'data': None
    }

@app.get('/assets/{asset_id}')
def get_asset_by_id(asset_id: int):
    for asset in assets:
        if asset['id'] == asset_id:
            return {
                'message': 'Tìm thấy thông tin thiết bị',
                'data': asset
            }
            
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")

@app.put('/assets/{asset_id}')
def update_asset(asset_id: int, payload: AssetPayload):
    
    valid_statuses = ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]
    if payload.status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")

    target_asset = None
    for asset in assets:
        if asset['id'] == asset_id:
            target_asset = asset
            break
            
    if not target_asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
        
    for asset in assets:
        if asset['serial_number'] == payload.serial_number and asset['id'] != asset_id:
            raise HTTPException(status_code=400, detail="Serial number đã thuộc về thiết bị khác")
            
    target_asset['serial_number'] = payload.serial_number
    target_asset['model'] = payload.model
    target_asset['stock_available'] = payload.stock_available
    target_asset['status'] = payload.status
    
    return {
        'message': 'Cập nhật cấu hình thiết bị thành công',
        'data': target_asset
    }

@app.delete('/assets/{asset_id}')
def delete_asset(asset_id: int):
    for asset in assets:
        if asset['id'] == asset_id:
            assets.remove(asset)
            return {
                'message': 'Xóa thiết bị thành công',
                'data': asset
            }
            
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")

@app.post('/allocations', status_code=status.HTTP_201_CREATED)
def create_allocation(allocation_id: int, payload: AllocationPayload):
    target_asset = None
    for asset in assets:
        if asset['id'] == payload.asset_id:
            target_asset = asset
            break
            
    if not target_asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
        
    if target_asset['status'] != "READY":
        raise HTTPException(status_code=400, detail="Thiết bị không sẵn sàng để cấp phát (đang lỗi, bảo trì hoặc đã hủy)")
        
    if payload.allocated_quantity > target_asset['stock_available']:
        raise HTTPException(status_code=400, detail="Số lượng yêu cầu cấp phát vượt quá số lượng tồn kho khả dụng")
        
    target_asset['stock_available'] -= payload.allocated_quantity
        
    allocation_data = {
        'id': allocation_id,
        'asset_id': payload.asset_id,
        'employee_email': payload.employee_email,
        'allocated_quantity': payload.allocated_quantity,
        'start_date': payload.start_date,
        'duration_months': payload.duration_months
    }
    
    allocations.append(allocation_data)
    
    return {
        'message': 'Thực hiện đăng ký cấp phát thiết bị thành công',
        'data': allocation_data
    }

@app.get('/allocations')
def get_allocations():
    return {
        'message': 'Lấy danh sách lịch sử cấp phát thành công',
        'data': allocations
    }