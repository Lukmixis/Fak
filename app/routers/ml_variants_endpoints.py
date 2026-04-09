
# ============================================================
# ENDPOINTS PARA MANEJO DE VARIANTES
# ============================================================

@router.get("/item/{ml_item_id}/variants")
def get_item_variants(ml_item_id: str, db: Session = Depends(get_db)):
    """
    Obtiene las variantes de una publicación de ML
    """
    config = db.query(MLConfig).first()
    if not config or not config.access_token:
        raise HTTPException(status_code=400, detail="No hay token ML")
    
    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    # Obtener info del item desde ML
    try:
        r = requests.get(f"https://api.mercadolibre.com/items/{ml_item_id}", headers=headers)
        r.raise_for_status()
        item_data = r.json()
        
        variations = item_data.get("variations", [])
        
        if not variations:
            return {
                "ml_item_id": ml_item_id,
                "title": item_data.get("title"),
                "has_variations": False,
                "variations": []
            }
        
        # Formatear variantes
        formatted_variations = []
        for var in variations:
            var_id = str(var.get("id"))
            
            # Obtener vinculación actual si existe
            ml_item_link = db.query(MLItem).filter(
                MLItem.ml_id == ml_item_id,
                MLItem.variation_id == var_id
            ).first()
            
            # Formatear atributos
            attrs = {}
            for attr_combo in var.get("attribute_combinations", []):
                attrs[attr_combo.get("name")] = attr_combo.get("value_name")
            
            formatted_variations.append({
                "variation_id": var_id,
                "attributes": attrs,
                "price": var.get("price"),
                "available_quantity": var.get("available_quantity"),
                "sold_quantity": var.get("sold_quantity"),
                "picture_id": var.get("picture_ids", [None])[0] if var.get("picture_ids") else None,
                "linked_to": ml_item_link.producto_codigo if ml_item_link else None,
                "is_excluded": ml_item_link.is_excluded if ml_item_link else False
            })
        
        return {
            "ml_item_id": ml_item_id,
            "title": item_data.get("title"),
            "has_variations": True,
            "variations": formatted_variations
        }
        
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Error consultando ML API: {str(e)}")


@router.post("/link/variant")
def link_variant_to_product(
    ml_item_id: str,
    variation_id: str,
    producto_codigo: str,
    stock_multiplier: float = 1.0,
    db: Session = Depends(get_db)
):
    """
    Vincula una variante específica de ML a un producto local
    """
    from ..models import Producto
    
    # Verificar que el producto existe
    producto = db.query(Producto).filter(Producto.codigo == producto_codigo).first()
    if not producto:
        raise HTTPException(status_code=404, detail=f"Producto {producto_codigo} no encontrado")
    
    # Verificar si ya existe vinculación
    existing = db.query(MLItem).filter(
        MLItem.ml_id == ml_item_id,
        MLItem.variation_id == variation_id
    ).first()
    
    if existing:
        # Actualizar
        existing.producto_codigo = producto_codigo
        existing.stock_multiplier = stock_multiplier
        existing.is_excluded = False
    else:
        # Obtener info de ML
        config = db.query(MLConfig).first()
        if not config or not config.access_token:
            raise HTTPException(status_code=400, detail="No hay token ML")
        
        headers = {"Authorization": f"Bearer {config.access_token}"}
        
        try:
            r = requests.get(f"https://api.mercadolibre.com/items/{ml_item_id}", headers=headers)
            r.raise_for_status()
            item_data = r.json()
            
            # Buscar la variante específica
            var_data = None
            for var in item_data.get("variations", []):
                if str(var.get("id")) == variation_id:
                    var_data = var
                    break
            
            if not var_data:
                raise HTTPException(status_code=404, detail="Variante no encontrada")
            
            # Extraer primer atributo como nombre/valor
            attrs = var_data.get("attribute_combinations", [])
            attr_name = attrs[0].get("name") if attrs else None
            attr_value = attrs[0].get("value_name") if attrs else None
            
            # Crear nueva vinculación
            new_link = MLItem(
                ml_id=ml_item_id,
                variation_id=variation_id,
                variation_attribute_name=attr_name,
                variation_attribute_value=attr_value,
                producto_codigo=producto_codigo,
                title=item_data.get("title"),
                price=var_data.get("price"),
                permalink=item_data.get("permalink"),
                thumbnail=var_data.get("picture_ids", [None])[0] if var_data.get("picture_ids") else None,
                stock_multiplier=stock_multiplier,
                is_excluded=False
            )
            db.add(new_link)
        
        except requests.exceptions.RequestException as e:
            raise HTTPException(status_code=500, detail=f"Error consultando ML: {str(e)}")
    
    db.commit()
    
    return {"status": "success", "message": f"Variante {variation_id} vinculada a {producto_codigo}"}
