from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from core.decorators import permission_required_attr
from core.utils import log_action
from inventory.models import StockMovement
from .models import Category, Product, Supplier, Customer
from .forms import CategoryForm, ProductForm, SupplierForm, CustomerForm


@login_required
@permission_required_attr('can_manage_stock')
def categories_list(request):
    q = request.GET.get('q','').strip()
    qs = Category.objects.filter(business=request.business)
    if q: qs = qs.filter(name__icontains=q)
    return render(request,'catalog/categories_list.html',{'categories':qs,'q':q})

@login_required
@permission_required_attr('can_manage_stock')
def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        obj = form.save(commit=False); obj.business=request.business; obj.save()
        log_action(request,'create','Category',obj.id,f'Created category {obj.name}')
        messages.success(request,'Category created.'); return redirect('categories_list')
    return render(request,'catalog/category_form.html',{'form':form,'title':'Add Category'})

@login_required
@permission_required_attr('can_manage_stock')
def category_edit(request, pk):
    obj = get_object_or_404(Category, pk=pk, business=request.business)
    form = CategoryForm(request.POST or None, instance=obj)
    if request.method=='POST' and form.is_valid():
        form.save(); log_action(request,'update','Category',obj.id,f'Updated category {obj.name}')
        messages.success(request,'Category updated.'); return redirect('categories_list')
    return render(request,'catalog/category_form.html',{'form':form,'title':'Edit Category'})

@login_required
@permission_required_attr('can_manage_stock')
def category_delete(request, pk):
    obj = get_object_or_404(Category, pk=pk, business=request.business)
    if request.method=='POST':
        log_action(request,'delete','Category',obj.id,f'Deleted category {obj.name}')
        obj.delete(); messages.success(request,'Category deleted.'); return redirect('categories_list')
    return render(request,'core/confirm_delete.html',{'object':obj,'cancel_url':'categories_list'})


@login_required
@permission_required_attr('can_manage_stock')
def products_list(request):
    qs = Product.objects.filter(business=request.business).select_related('category','supplier')
    q = request.GET.get('q','').strip()
    category = request.GET.get('category','')
    stock = request.GET.get('stock','')
    if q:
        qs = qs.filter(Q(name__icontains=q)|Q(sku__icontains=q)|Q(barcode__icontains=q))
    if category: qs = qs.filter(category_id=category)
    if stock == 'low': qs = [p for p in qs if p.is_low_stock]
    elif stock == 'out': qs = [p for p in qs if p.is_out_of_stock]
    elif stock == 'in': qs = [p for p in qs if p.stock_quantity > p.minimum_stock]
    categories = Category.objects.filter(business=request.business)
    return render(request,'catalog/products_list.html',{'products':qs,'q':q,'categories':categories,'selected_category':category,'stock':stock})

@login_required
@permission_required_attr('can_manage_stock')
def product_create(request):
    form = ProductForm(request.POST or None, request.FILES or None, business=request.business)
    if request.method=='POST' and form.is_valid():
        obj = form.save(commit=False); obj.business=request.business
        # set average cost initial to purchase price if opening stock exists
        if not obj.average_cost:
            obj.average_cost = obj.purchase_price or 0
        obj.save()
        if obj.stock_quantity:
            StockMovement.objects.create(business=request.business, product=obj, movement_type='in', quantity=obj.stock_quantity,
                                         unit_cost=obj.average_cost or obj.purchase_price or 0, reference='OPENING', note='Opening stock', created_by=request.user)
        log_action(request,'create','Product',obj.id,f'Created product {obj.name}')
        messages.success(request,'Product created.'); return redirect('products_list')
    return render(request,'catalog/product_form.html',{'form':form,'title':'Add Product'})

@login_required
@permission_required_attr('can_manage_stock')
def product_edit(request, pk):
    obj = get_object_or_404(Product, pk=pk, business=request.business)
    old_qty = obj.stock_quantity
    form = ProductForm(request.POST or None, request.FILES or None, instance=obj, business=request.business)
    if request.method=='POST' and form.is_valid():
        product = form.save()
        # if manual stock changed, log adjustment movement
        if product.stock_quantity != old_qty:
            diff = product.stock_quantity - old_qty
            StockMovement.objects.create(business=request.business, product=product, movement_type='adjustment', quantity=diff,
                                         unit_cost=product.average_cost or product.purchase_price or 0, reference='MANUAL-EDIT', note='Stock changed via product edit', created_by=request.user)
        log_action(request,'update','Product',obj.id,f'Updated product {obj.name}')
        messages.success(request,'Product updated.'); return redirect('products_list')
    return render(request,'catalog/product_form.html',{'form':form,'title':'Edit Product','product':obj})

@login_required
@permission_required_attr('can_manage_stock')
def product_detail(request, pk):
    obj = get_object_or_404(Product.objects.select_related('category','supplier'), pk=pk, business=request.business)
    movements = obj.stock_movements.select_related('created_by').order_by('-created_at')[:50]
    return render(request,'catalog/product_detail.html',{'product':obj,'movements':movements})

@login_required
@permission_required_attr('can_manage_stock')
def product_delete(request, pk):
    obj = get_object_or_404(Product, pk=pk, business=request.business)
    if request.method=='POST':
        obj.status='archived'; obj.save(update_fields=['status'])
        log_action(request,'archive','Product',obj.id,f'Archived product {obj.name}')
        messages.success(request,'Product archived.'); return redirect('products_list')
    return render(request,'core/confirm_delete.html',{'object':obj,'cancel_url':'products_list','action_label':'Archive'})


# Suppliers
@login_required
@permission_required_attr('can_manage_stock')
def suppliers_list(request):
    q=request.GET.get('q','').strip()
    qs=Supplier.objects.filter(business=request.business)
    if q: qs=qs.filter(Q(name__icontains=q)|Q(company_name__icontains=q)|Q(phone__icontains=q))
    return render(request,'catalog/suppliers_list.html',{'suppliers':qs,'q':q})

@login_required
@permission_required_attr('can_manage_stock')
def supplier_create(request):
    form=SupplierForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        obj=form.save(commit=False); obj.business=request.business; obj.save()
        log_action(request,'create','Supplier',obj.id,f'Created supplier {obj.name}')
        messages.success(request,'Supplier created.'); return redirect('suppliers_list')
    return render(request,'catalog/supplier_form.html',{'form':form,'title':'Add Supplier'})

@login_required
@permission_required_attr('can_manage_stock')
def supplier_edit(request, pk):
    obj=get_object_or_404(Supplier, pk=pk, business=request.business)
    form=SupplierForm(request.POST or None, instance=obj)
    if request.method=='POST' and form.is_valid():
        form.save(); log_action(request,'update','Supplier',obj.id,f'Updated supplier {obj.name}')
        messages.success(request,'Supplier updated.'); return redirect('suppliers_list')
    return render(request,'catalog/supplier_form.html',{'form':form,'title':'Edit Supplier'})

@login_required
@permission_required_attr('can_manage_stock')
def supplier_detail(request, pk):
    obj=get_object_or_404(Supplier, pk=pk, business=request.business)
    purchases=obj.purchases.order_by('-purchase_date')[:50]
    payments=obj.purchase_payments.order_by('-payment_date')[:50]
    return render(request,'catalog/supplier_detail.html',{'supplier':obj,'purchases':purchases,'payments':payments})


# Customers
@login_required
@permission_required_attr('can_sell')
def customers_list(request):
    q=request.GET.get('q','').strip()
    qs=Customer.objects.filter(business=request.business)
    if q: qs=qs.filter(Q(name__icontains=q)|Q(phone__icontains=q)|Q(email__icontains=q))
    return render(request,'catalog/customers_list.html',{'customers':qs,'q':q})

@login_required
@permission_required_attr('can_sell')
def customer_create(request):
    form=CustomerForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        obj=form.save(commit=False); obj.business=request.business; obj.save()
        messages.success(request,'Customer saved.'); return redirect('customers_list')
    return render(request,'catalog/customer_form.html',{'form':form,'title':'Add Customer'})

@login_required
@permission_required_attr('can_sell')
def customer_edit(request, pk):
    obj=get_object_or_404(Customer, pk=pk, business=request.business)
    form=CustomerForm(request.POST or None, instance=obj)
    if request.method=='POST' and form.is_valid():
        form.save(); messages.success(request,'Customer updated.'); return redirect('customers_list')
    return render(request,'catalog/customer_form.html',{'form':form,'title':'Edit Customer'})

@login_required
@permission_required_attr('can_sell')
def customer_detail(request, pk):
    obj=get_object_or_404(Customer, pk=pk, business=request.business)
    sales=obj.sales.order_by('-sale_date')[:50]
    payments=obj.sale_payments.order_by('-payment_date')[:50]
    return render(request,'catalog/customer_detail.html',{'customer':obj,'sales':sales,'payments':payments})
