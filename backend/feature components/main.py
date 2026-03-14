import os
import re
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv
load_dotenv()
app = FastAPI(title="Trinity AI Backend")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("API key not found. Check your .env file.")
class ComponentAnalysisRequest(BaseModel):
    description: str
    container_mass_kg: float
class ComponentSpec(BaseModel):
    name: str
    specifications: dict
class Pricing(BaseModel):
    amount: float
    currency: str
    vat_included: bool
class ComponentAnalysisResponse(BaseModel):
    input_container_mass_kg: float
    safety_factor: int = 7
    required_capacity_kg: float
    product_name: str
    original_swl: str
    swl_in_kg: float
    is_suitable: bool
    components: list[ComponentSpec]
    pricing: Optional[Pricing] = None
def extract_swl_from_description(text: str) -> tuple[str, float]:
    """Extract SWL value from description text. Returns (original_swl, swl_in_kg)"""
    patterns = [
        r'SWL:\s*([\d.]+)\s*Te',
        r'SWL\s*([\d.]+)\s*Te',
        r'WLL:\s*([\d.]+)\s*Te',
        r'WLL\s*([\d.]+)\s*Te',
        r'([\d.]+)\s*Te',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            swl_te = float(match.group(1))
            swl_kg = swl_te * 1000
            return f"{swl_te} Te", swl_kg
    
    return "", 0.0
def extract_price_from_description(text: str) -> Optional[dict]:
    """Extract price information from description."""
    patterns = [
        r'([\d\s]+)\s*тг\s*с\s*ндс',
        r'([\d,]+)\s*KZT',
        r'€\s*([\d.,]+)',
        r'\$\s*([\d.,]+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount_str = match.group(1).replace(' ', '').replace(',', '')
            try:
                amount = float(amount_str)
                currency = "KZT" if "тг" in pattern or "KZT" in pattern else "EUR" if "€" in pattern else "USD"
                return {
                    "amount": amount,
                    "currency": currency,
                    "vat_included": "ндс" in text.lower() or "vat" in text.lower()
                }
            except ValueError:
                continue
    
    return None
@app.post("/analyze-component", response_model=ComponentAnalysisResponse)
def analyze_component(request: ComponentAnalysisRequest):
    if request.container_mass_kg <= 0:
        raise HTTPException(status_code=400, detail="container_mass_kg must be greater than 0")
    
    required_capacity_kg = request.container_mass_kg * 7
    
    original_swl, swl_in_kg = extract_swl_from_description(request.description)
    
    is_suitable = swl_in_kg >= required_capacity_kg if swl_in_kg > 0 else False
    
    ai_prompt = f"""Analyze the following crane lifting equipment description and extract all components with their specifications. Return a JSON object with exactly this structure:
{{
  "product_name": "string",
  "components": [
    {{
      "name": "component name",
      "specifications": {{"key": "value"}}
    }}
  ]
}}
Description: {request.description}
Extract ALL components including: wire rope, fittings, assemblies, hardware, specifications, standards, etc. Use "N/A" for unknown values. Be specific with measurements."""
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "arcee-ai/trinity-large-preview:free",
                "messages": [
                    {"role": "user", "content": ai_prompt}
                ],
                "reasoning": {"enabled": True}
            },
            timeout=60
        )
        
        result = response.json()
        
        if "choices" not in result:
            raise HTTPException(status_code=400, detail=f"AI API error: {result}")
        
        ai_content = result["choices"][0]["message"].get("content", "")
        
        json_match = re.search(r'\{[\s\S]*\}', ai_content)
        if json_match:
            import json
            try:
                parsed = json.loads(json_match.group())
                product_name = parsed.get("product_name", "Unknown Product")
                components = [
                    ComponentSpec(
                        name=c.get("name", "Unknown"),
                        specifications=c.get("specifications", {})
                    ) for c in parsed.get("components", [])
                ]
            except json.JSONDecodeError:
                product_name = ai_content[:100]
                components = []
        else:
            product_name = "Unable to parse"
            components = []
        
        pricing_data = extract_price_from_description(request.description)
        pricing = None
        if pricing_data:
            pricing = Pricing(**pricing_data)
        
        return ComponentAnalysisResponse(
            input_container_mass_kg=request.container_mass_kg,
            safety_factor=7,
            required_capacity_kg=required_capacity_kg,
            product_name=product_name,
            original_swl=original_swl if original_swl else "Not specified",
            swl_in_kg=swl_in_kg if swl_in_kg > 0 else 0,
            is_suitable=is_suitable,
            components=components,
            pricing=pricing
        )
        
    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Request error: {str(e)}")
@app.get("/")
def root():
    return {"message": "Trinity AI Backend - POST to /analyze-component"}
@app.get("/health")
def health():
    return {"status": "healthy"}