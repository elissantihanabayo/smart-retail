from django import forms
from .models import Category, Product, Supplier, Customer

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name','description']
        widgets = {
            'name': forms.TextInput(attrs={'class':'form-control'}),
            'description': forms.Textarea(attrs={'class':'form-control','rows':2}),
        }

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name','company_name','phone','email','address','notes']
        widgets = {
            'name': forms.TextInput(attrs={'class':'form-control'}),
            'company_name': forms.TextInput(attrs={'class':'form-control'}),
            'phone': forms.TextInput(attrs={'class':'form-control'}),
            'email': forms.EmailInput(attrs={'class':'form-control'}),
            'address': forms.Textarea(attrs={'class':'form-control','rows':2}),
            'notes': forms.Textarea(attrs={'class':'form-control','rows':2}),
        }

class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name','phone','email','address','is_walk_in']
        widgets = {
            'name': forms.TextInput(attrs={'class':'form-control'}),
            'phone': forms.TextInput(attrs={'class':'form-control'}),
            'email': forms.EmailInput(attrs={'class':'form-control'}),
            'address': forms.Textarea(attrs={'class':'form-control','rows':2}),
            'is_walk_in': forms.CheckboxInput(attrs={'class':'form-check-input'}),
        }

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name','sku','barcode','category','supplier','description','image','purchase_price','selling_price',
                  'unit_name','pack_name','units_per_pack','minimum_stock','stock_quantity','status']
        widgets = {
            'name': forms.TextInput(attrs={'class':'form-control'}),
            'sku': forms.TextInput(attrs={'class':'form-control'}),
            'barcode': forms.TextInput(attrs={'class':'form-control'}),
            'category': forms.Select(attrs={'class':'form-select'}),
            'supplier': forms.Select(attrs={'class':'form-select'}),
            'description': forms.Textarea(attrs={'class':'form-control','rows':2}),
            'image': forms.ClearableFileInput(attrs={'class':'form-control'}),
            'purchase_price': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0'}),
            'selling_price': forms.NumberInput(attrs={'class':'form-control','step':'0.01','min':'0'}),
            'unit_name': forms.TextInput(attrs={'class':'form-control','placeholder':'piece/bottle/kg'}),
            'pack_name': forms.TextInput(attrs={'class':'form-control','placeholder':'box/carton'}),
            'units_per_pack': forms.NumberInput(attrs={'class':'form-control','min':'1'}),
            'minimum_stock': forms.NumberInput(attrs={'class':'form-control','min':'0'}),
            'stock_quantity': forms.NumberInput(attrs={'class':'form-control'}),
            'status': forms.Select(attrs={'class':'form-select'}),
        }
    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business:
            self.fields['category'].queryset = Category.objects.filter(business=business)
            self.fields['supplier'].queryset = Supplier.objects.filter(business=business)
        self.fields['category'].required = False
        self.fields['supplier'].required = False
