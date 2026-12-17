from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from core.decorators import permission_required_attr
from core.utils import log_action
from catalog.models import Product
from .models import StockMovement, StockAdjustment
from .forms import StockAdjustmentForm


@login_required
@permission_required_attr('can_manage_stock')
def inventory_list(request):
    qs = Product.objects.filter(business=request.business, status='active').select_related('category','supplier').order_by('name')
    stock = request.GET.get('stock','')
    if stock == 'low':
        qs = [p for p in qs if p.is_low_stock]
    elif stock == 'out':
        qs = [p for p in qs if p.is_out_of_stock]
    items = qs if isinstance(qs, list) else list(qs)
    total_value = sum((p.stock_value for p in items), 0)
    return render(request,'inventory/inventory_list.html',{'products':items,'stock':stock,'total_value':total_value})


@login_required
@permission_required_attr('can_manage_stock')
def movements_list(request):
    qs = StockMovement.objects.filter(business=request.business).select_related('product','created_by').order_by('-created_at')
    product_id = request.GET.get('product')
    if product_id: qs = qs.filter(product_id=product_id)
    products = Product.objects.filter(business=request.business)
    return render(request,'inventory/movements_list.html',{'movements':qs[:300],'products':products,'product_id':product_id})


@login_required
@permission_required_attr('can_manage_stock')
def adjustment_create(request):
    form = StockAdjustmentForm(request.POST or None, business=request.business)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            adj = form.save(commit=False)
            adj.business = request.business
            adj.created_by = request.user
            product = adj.product
            new_qty = product.stock_quantity + int(adj.quantity_change)
            if new_qty < 0 and not request.business.settings.allow_negative_stock:
                messages.error(request, f'Adjustment would make stock negative for {product.name}.')
                return render(request,'inventory/adjustment_form.html',{'form':form})
            adj.save()
            product.stock_quantity = new_qty
            product.save(update_fields=['stock_quantity'])
            StockMovement.objects.create(
                business=request.business, product=product, movement_type='adjustment',
                quantity=adj.quantity_change, unit_cost=product.average_cost or product.purchase_price or 0,
                reference=f'ADJ-{adj.id}', note=f'{adj.get_reason_display()}: {adj.note}', created_by=request.user
            )
            log_action(request,'stock_adjustment','Product',product.id, f'Adjusted {product.name} by {adj.quantity_change} ({adj.reason})')
        messages.success(request,'Stock adjustment recorded.')
        return redirect('inventory_list')
    return render(request,'inventory/adjustment_form.html',{'form':form})


@login_required
@permission_required_attr('can_manage_stock')
def adjustments_list(request):
    qs = StockAdjustment.objects.filter(business=request.business).select_related('product','created_by').order_by('-created_at')
    return render(request,'inventory/adjustments_list.html',{'adjustments':qs[:300]})
