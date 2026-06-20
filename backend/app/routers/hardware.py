"""
Hardware profiling API routes.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import platform
import psutil
from app.core.database import get_db
from app.models.hardware_profile import HardwareProfile

router = APIRouter(prefix="/api/hardware", tags=["hardware"])


@router.get("/detect")
async def detect_hardware():
    """Detect current system hardware."""
    import sys

    cpu_info = {
        "model": platform.processor() or "Unknown CPU",
        "cores": psutil.cpu_count(logical=False) or psutil.cpu_count(),
        "threads": psutil.cpu_count(logical=True),
    }

    mem = psutil.virtual_memory()
    ram_info = {
        "total_gb": round(mem.total / (1024**3), 2),
        "available_gb": round(mem.available / (1024**3), 2),
    }

    # Try to detect GPU
    gpu_info = {"model": "Unknown", "vram_gb": 0, "count": 0}
    try:
        import subprocess
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            if lines and lines[0]:
                parts = lines[0].split(",")
                gpu_info["model"] = parts[0].strip()
                if len(parts) > 1:
                    vram_str = parts[1].strip().split()[0]
                    gpu_info["vram_gb"] = round(int(vram_str) / 1024, 2)
                gpu_info["count"] = len(lines)
    except Exception:
        pass

    return {
        "cpu": cpu_info,
        "ram": ram_info,
        "gpu": gpu_info,
        "os": f"{platform.system()} {platform.release()}",
        "python_version": sys.version.split()[0],
    }


@router.get("/profiles")
async def list_profiles(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(HardwareProfile).order_by(HardwareProfile.detected_at.desc()))
    return result.scalars().all()
