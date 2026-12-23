from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class LanguageCapabilities(BaseModel):
    language_detection: bool = True
    parsing: bool = False
    structural_analysis: bool = False
    humanization: bool = False
    formatting: bool = False
    syntax_validation: bool = False
    compilation: bool = False
    testing: bool = False
    benchmarking: bool = False
    compiler_ir: bool = False
    gpu_analysis: bool = False


class LanguageDescriptor(BaseModel):
    id: str
    name: str
    extensions: List[str]
    support_level: str = Field(
        description="full | partial | static_only | planned"
    )
    capabilities: LanguageCapabilities
    notes: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    environment: Dict[str, str]
    toolchains: Dict[str, dict]
    llm_configured: bool
    llm_provider: str
