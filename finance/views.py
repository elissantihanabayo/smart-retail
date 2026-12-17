from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from core.decorators import permission_required_attr
from core.utils import log_action
from .models import Expense, ExpenseCategory
from .forms import ExpenseForm, ExpenseCategoryForm


@login_required
@permission_required_attr('can_record_expenses')
def expenses_list(request):
    qs = Expense.objects.filter(business=request.business).select_related('category','recorded_by').order_by('-expense_date','-id')
    q = request.GET.get('q','').strip()
    cat = request.GET.get('category','')
    if q: qs = qs.filter(description__icontains=q)
    if cat: qs = qs.filter(category_id=cat)
    total = qs.aggregate(t=Sum('amount'))['t'] or 0
    categories = ExpenseCategory.objects.filter(business=request.business)
    return render(request,'finance/expenses_list.html',{'expenses':qs,'q':q,'categories':categories,'selected_category':cat,'total':total})


@login_required
@permission_required_attr('can_record_expenses')
def expense_create(request):
    form = ExpenseForm(request.POST or None, request.FILES or None, business=request.business)
    if request.method=='POST' and form.is_valid():
        obj = form.save(commit=False); obj.business=request.business; obj.recorded_by=request.user; obj.save()
        log_action(request,'create','Expense',obj.id,f'Expense recorded: {obj.description} {obj.amount}')
        messages.success(request,'Expense recorded.'); return redirect('expenses_list')
    return render(request,'finance/expense_form.html',{'form':form,'title':'Add Expense'})


@login_required
@permission_required_attr('can_record_expenses')
def expense_edit(request, pk):
    obj = get_object_or_404(Expense, pk=pk, business=request.business)
    form = ExpenseForm(request.POST or None, request.FILES or None, instance=obj, business=request.business)
    if request.method=='POST' and form.is_valid():
        form.save(); log_action(request,'update','Expense',obj.id,f'Updated expense {obj.description}')
        messages.success(request,'Expense updated.'); return redirect('expenses_list')
    return render(request,'finance/expense_form.html',{'form':form,'title':'Edit Expense'})


@login_required
@permission_required_attr('can_record_expenses')
def expense_delete(request, pk):
    obj = get_object_or_404(Expense, pk=pk, business=request.business)
    if request.method=='POST':
        log_action(request,'delete','Expense',obj.id,f'Deleted expense {obj.description} {obj.amount}')
        obj.delete(); messages.success(request,'Expense deleted.'); return redirect('expenses_list')
    return render(request,'core/confirm_delete.html',{'object':obj,'cancel_url':'expenses_list'})


@login_required
@permission_required_attr('can_record_expenses')
def expense_categories(request):
    form = ExpenseCategoryForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        obj=form.save(commit=False); obj.business=request.business; obj.save()
        messages.success(request,'Expense category added.'); return redirect('expense_categories')
    categories = ExpenseCategory.objects.filter(business=request.business)
    return render(request,'finance/expense_categories.html',{'form':form,'categories':categories})
