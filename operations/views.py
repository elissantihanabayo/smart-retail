from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.db.models import Q, Sum
from core.decorators import permission_required_attr
from core.utils import log_action, notify, generate_reference
from catalog.models import Product, Supplier, Customer
from inventory.models import StockMovement
from .models import Purchase, PurchaseItem, PurchasePayment, Sale, SaleItem, SalePayment, SaleReturn
from .forms import PurchaseForm, PurchasePaymentForm, SaleReturnForm


@login_required
@permission_required_attr('can_manage_stock')
def purchases_list(request):
    qs = Purchase.objects.filter(business=request.business).select_related('supplier','created_by').order_by('-purchase_date','-id')
    q = request.GET.get('q','').strip(); status=request.GET.get('status','')
    if q: qs = qs.filter(Q(reference__icontains=q)|Q(supplier__name__icontains=q))
    if status: qs = qs.filter(status=status)
    return render(request,'operations/purchases_list.html',{'purchases':qs,'q':q,'status':status})


@login_required
@permission_required_attr('can_manage_stock')
def purchase_create(request):
    business = request.business
    if request.method == 'POST':
        form = PurchaseForm(request.POST, business=business)
        if form.is_valid():
            with transaction.atomic():
                purchase = form.save(commit=False)
                purchase.business = business
                purchase.created_by = request.user
                if not purchase.reference:
                    purchase.reference = generate_reference('PUR', business)
                purchase.save()
                items = _parse_purchase_items(request, business)
                if not items:
                    messages.error(request, 'Add at least one valid purchase item.')
                    transaction.set_rollback(True)
                    return render(request,'operations/purchase_form.html',{'form':form,'products':Product.objects.filter(business=business,status='active'),'title':'Create Purchase'})
                for item in items:
                    PurchaseItem.objects.create(purchase=purchase, **item)
                purchase.recalc_totals()
                log_action(request,'create','Purchase',purchase.id,f'Created purchase {purchase.reference}')
                messages.success(request, f'Purchase {purchase.reference} created.')
                return redirect('purchase_detail', pk=purchase.pk)
    else:
        form = PurchaseForm(initial={'reference': generate_reference('PUR', business), 'status':'draft'}, business=business)
    products = Product.objects.filter(business=business, status='active').order_by('name')
    return render(request,'operations/purchase_form.html',{'form':form,'products':products,'title':'Create Purchase'})


def _parse_purchase_items(request, business):
    items = []
    product_ids = request.POST.getlist('product_id[]')
    packs = request.POST.getlist('packs[]')
    pieces = request.POST.getlist('pieces[]')
    costs = request.POST.getlist('unit_cost[]')
    for i, pid in enumerate(product_ids):
        if not pid: continue
        product = Product.objects.filter(pk=pid, business=business).first()
        if not product: continue
        pkgs = int(packs[i] or 0) if i < len(packs) else 0
        pcs = int(pieces[i] or 0) if i < len(pieces) else 0
        qty = pkgs * int(product.units_per_pack or 1) + pcs
        cost = Decimal(costs[i] or 0) if i < len(costs) else Decimal('0')
        if qty > 0:
            items.append({'product':product,'quantity_packs':pkgs,'quantity_pieces':pcs,'quantity_total':qty,'unit_cost':cost,'line_total':Decimal(qty)*cost})
    return items


@login_required
@permission_required_attr('can_manage_stock')
def purchase_detail(request, pk):
    purchase = get_object_or_404(Purchase.objects.select_related('supplier','created_by'), pk=pk, business=request.business)
    items = purchase.items.select_related('product')
    payments = purchase.payments.select_related('created_by')
    form = PurchasePaymentForm()
    return render(request,'operations/purchase_detail.html',{'purchase':purchase,'items':items,'payments':payments,'payment_form':form})


@login_required
@permission_required_attr('can_manage_stock')
def purchase_receive(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk, business=request.business)
    if purchase.status == 'received':
        messages.info(request, 'Purchase already received.')
        return redirect('purchase_detail', pk=pk)
    with transaction.atomic():
        for item in purchase.items.select_related('product'):
            product = item.product
            qty = int(item.quantity_total)
            if qty <= 0: continue
            old_stock = int(product.stock_quantity)
            old_cost = Decimal(product.average_cost or product.purchase_price or 0)
            new_stock = old_stock + qty
            # weighted average cost per smallest unit
            if new_stock > 0:
                new_avg = ((Decimal(old_stock) * old_cost) + (Decimal(qty) * Decimal(item.unit_cost))) / Decimal(new_stock)
            else:
                new_avg = Decimal(item.unit_cost)
            product.stock_quantity = new_stock
            product.average_cost = new_avg.quantize(Decimal('0.0001'))
            product.purchase_price = Decimal(item.unit_cost)
            product.save(update_fields=['stock_quantity','average_cost','purchase_price'])
            item.received_quantity = qty
            item.save(update_fields=['received_quantity'])
            StockMovement.objects.create(
                business=request.business, product=product, movement_type='purchase', quantity=qty,
                unit_cost=item.unit_cost, reference=purchase.reference, note=f'Purchase received ({purchase.reference})', created_by=request.user
            )
        purchase.status = 'received'
        purchase.received_at = timezone.now()
        purchase.received_by = request.user
        purchase.save(update_fields=['status','received_at','received_by'])
        log_action(request,'receive','Purchase',purchase.id,f'Received purchase {purchase.reference} into stock')
        notify(request.business, f'Purchase received: {purchase.reference}', f'Purchase {purchase.reference} from {purchase.supplier.name} was received and stock updated.', type='purchase', link=f'/operations/purchases/{purchase.id}/')
    messages.success(request, 'Purchase received and inventory updated.')
    return redirect('purchase_detail', pk=pk)


@login_required
@permission_required_attr('can_manage_stock')
def purchase_add_payment(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk, business=request.business)
    if request.method == 'POST':
        form = PurchasePaymentForm(request.POST)
        if form.is_valid():
            pay = form.save(commit=False)
            pay.business = request.business
            pay.purchase = purchase
            pay.supplier = purchase.supplier
            pay.created_by = request.user
            pay.save()
            purchase.recalc_totals()
            log_action(request,'payment','Purchase',purchase.id,f'Payment {pay.amount} recorded for {purchase.reference}')
            messages.success(request, 'Payment recorded.')
    return redirect('purchase_detail', pk=pk)


# SALES / POS
@login_required
@permission_required_attr('can_sell')
def pos_view(request):
    business = request.business
    products = Product.objects.filter(business=business, status='active').select_related('category').order_by('name')
    customers = Customer.objects.filter(business=business).order_by('name')
    # ensure walk-in exists
    walkin, _ = Customer.objects.get_or_create(business=business, is_walk_in=True, defaults={'name':'Walk-in Customer'})
    if request.method == 'POST':
        try:
            with transaction.atomic():
                sale = _create_sale_from_post(request, business, walkin)
                messages.success(request, f'Sale {sale.reference} completed.')
                return redirect('sale_detail', pk=sale.pk)
        except ValueError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f'Could not complete sale: {e}')
    return render(request,'operations/pos.html',{'products':products,'customers':customers,'walkin':walkin})


def _create_sale_from_post(request, business, walkin):
    product_ids = request.POST.getlist('product_id[]')
    packs = request.POST.getlist('packs[]')
    pieces = request.POST.getlist('pieces[]')
    prices = request.POST.getlist('price[]')
    items_data = []
    for i, pid in enumerate(product_ids):
        if not pid: continue
        product = Product.objects.select_for_update().get(pk=pid, business=business)
        pkgs = int(packs[i] or 0) if i < len(packs) else 0
        pcs = int(pieces[i] or 0) if i < len(pieces) else 0
        qty = pkgs * int(product.units_per_pack or 1) + pcs
        if qty <= 0: continue
        price = Decimal(prices[i] or product.selling_price or 0) if i < len(prices) else Decimal(product.selling_price or 0)
        if qty > product.stock_quantity and not business.settings.allow_negative_stock:
            raise ValueError(f'Not enough stock for {product.name}. Available: {product.stock_quantity}, requested: {qty}.')
        items_data.append((product, pkgs, pcs, qty, price))
    if not items_data:
        raise ValueError('Add at least one product to the sale.')

    customer_id = request.POST.get('customer_id')
    customer = Customer.objects.filter(pk=customer_id, business=business).first() if customer_id else walkin
    if not customer:
        customer = walkin
    discount = Decimal(request.POST.get('discount_amount') or 0)
    tax_amount = Decimal('0')
    if business.tax_enabled and business.tax_rate:
        # tax on subtotal-discount
        pass
    subtotal = sum((qty*price for _,_,_,qty,price in items_data), Decimal('0'))
    if business.tax_enabled and business.tax_rate:
        tax_amount = ((subtotal - discount) * Decimal(business.tax_rate) / Decimal('100')).quantize(Decimal('0.01'))
    total = subtotal - discount + tax_amount
    amount_paid = Decimal(request.POST.get('amount_paid') or 0)
    payment_method = request.POST.get('payment_method','cash')
    if payment_method == 'credit' and amount_paid > total:
        amount_paid = total

    sale = Sale.objects.create(
        business=business, customer=customer, reference=generate_reference('SAL', business),
        sale_date=timezone.now(), status='completed', subtotal=subtotal, discount_amount=discount,
        tax_amount=tax_amount, total_amount=total, amount_paid=Decimal('0'), created_by=request.user,
        notes=request.POST.get('notes','')
    )
    cogs_total = Decimal('0')
    for product, pkgs, pcs, qty, price in items_data:
        unit_cost = Decimal(product.average_cost or product.purchase_price or 0)
        SaleItem.objects.create(sale=sale, product=product, quantity_packs=pkgs, quantity_pieces=pcs,
                               quantity_total=qty, unit_price=price, unit_cost=unit_cost,
                               line_total=qty*price, cost_total=qty*unit_cost)
        product.stock_quantity = int(product.stock_quantity) - int(qty)
        product.save(update_fields=['stock_quantity'])
        StockMovement.objects.create(business=business, product=product, movement_type='sale', quantity=-qty,
                                     unit_cost=unit_cost, reference=sale.reference, note=f'Sale {sale.reference}', created_by=request.user)
        cogs_total += (qty * unit_cost)
    # payment record
    if amount_paid > 0:
        SalePayment.objects.create(business=business, sale=sale, customer=customer if not customer.is_walk_in else None,
                                   amount=amount_paid, method=payment_method if payment_method != 'credit' else 'cash',
                                   created_by=request.user, note='Payment at sale')
    sale.cost_of_goods = cogs_total
    sale.gross_profit = total - cogs_total
    sale.recalc_totals() # sets amount_paid/payment_status
    log_action(request,'create','Sale',sale.id,f'Created sale {sale.reference} total {sale.total_amount}')
    notify(business, f'Sale completed: {sale.reference}', f'Sale {sale.reference} for {sale.total_amount} {business.currency} was completed.', type='sale', link=f'/operations/sales/{sale.id}/')
    return sale


@login_required
@permission_required_attr('can_sell')
def sales_list(request):
    qs = Sale.objects.filter(business=request.business).select_related('customer','created_by').order_by('-sale_date')
    q = request.GET.get('q','').strip()
    status = request.GET.get('status','')
    if q: qs = qs.filter(Q(reference__icontains=q)|Q(customer__name__icontains=q))
    if status: qs = qs.filter(status=status)
    return render(request,'operations/sales_list.html',{'sales':qs,'q':q,'status':status})


@login_required
@permission_required_attr('can_sell')
def sale_detail(request, pk):
    sale = get_object_or_404(Sale.objects.select_related('customer','created_by'), pk=pk, business=request.business)
    items = sale.items.select_related('product')
    payments = sale.payments.select_related('created_by')
    return render(request,'operations/sale_detail.html',{'sale':sale,'items':items,'payments':payments})


@login_required
@permission_required_attr('can_sell')
def sale_add_payment(request, pk):
    sale = get_object_or_404(Sale, pk=pk, business=request.business)
    if request.method == 'POST':
        amount = Decimal(request.POST.get('amount') or 0)
        method = request.POST.get('method','cash')
        if amount > 0:
            SalePayment.objects.create(business=request.business, sale=sale, customer=sale.customer if sale.customer and not sale.customer.is_walk_in else None,
                                       amount=amount, method=method, created_by=request.user, reference=request.POST.get('reference',''), note=request.POST.get('note',''))
            sale.recalc_totals()
            log_action(request,'payment','Sale',sale.id,f'Payment {amount} recorded for {sale.reference}')
            messages.success(request,'Payment recorded.')
    return redirect('sale_detail', pk=pk)


@login_required
@permission_required_attr('can_sell')
def sale_return_view(request, pk):
    sale = get_object_or_404(Sale, pk=pk, business=request.business)
    if sale.status != 'completed':
        messages.error(request, 'Only completed sales can be returned.')
        return redirect('sale_detail', pk=pk)
    if request.method == 'POST':
        reason = request.POST.get('reason','')
        refund = Decimal(request.POST.get('refund_amount') or 0)
        with transaction.atomic():
            # simple full return: restock items and mark sale returned
            for item in sale.items.select_related('product'):
                product = item.product
                product.stock_quantity = int(product.stock_quantity) + int(item.quantity_total)
                product.save(update_fields=['stock_quantity'])
                StockMovement.objects.create(business=request.business, product=product, movement_type='return_in', quantity=item.quantity_total,
                                             unit_cost=item.unit_cost, reference=sale.reference, note=f'Return for sale {sale.reference}', created_by=request.user)
            SaleReturn.objects.create(business=request.business, sale=sale, reason=reason, refund_amount=refund, created_by=request.user)
            sale.status = 'returned'
            sale.save(update_fields=['status'])
            log_action(request,'return','Sale',sale.id,f'Returned sale {sale.reference}. Refund {refund}. Reason: {reason}')
            messages.success(request,'Sale return recorded and stock restored.')
        return redirect('sale_detail', pk=pk)
    return render(request,'operations/sale_return.html',{'sale':sale})
