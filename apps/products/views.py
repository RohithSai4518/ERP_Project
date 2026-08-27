from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from apps.core.services import NumberingSequenceService
from apps.organization.services import OrganizationService
from .models import Product, ProductCategory, Brand, UnitOfMeasure, ProductVariant, PriceTier, ProductSpecification, ProductStatus
from .forms import ProductForm, ProductCategoryForm, BrandForm, PriceTierForm, ProductSpecificationForm
from .services import ProductService

class ProductListView(LoginRequiredMixin, ListView):
    model = Product
    template_name = 'products/product_list.html'
    context_object_name = 'products'
    paginate_by = 25

    def get_queryset(self):
        qs = Product.objects.select_related('category', 'brand', 'uom').all().order_by('name')
        q = self.request.GET.get('q')
        cat = self.request.GET.get('category')
        brand = self.request.GET.get('brand')
        status = self.request.GET.get('status')

        if q:
            qs = qs.filter(
                Q(sku__icontains=q) |
                Q(barcode__icontains=q) |
                Q(name__icontains=q) |
                Q(description__icontains=q)
            )
        if cat:
            qs = qs.filter(category_id=cat)
        if brand:
            qs = qs.filter(brand_id=brand)
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = ProductCategory.objects.all()
        ctx['brands'] = Brand.objects.all()
        ctx['statuses'] = ProductStatus.choices
        ctx['total_products'] = Product.objects.count()
        return ctx

class ProductDetailView(LoginRequiredMixin, DetailView):
    model = Product
    template_name = 'products/product_detail.html'
    context_object_name = 'product'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        p = self.object
        ctx['variants'] = p.variants.all()
        ctx['price_tiers'] = p.price_tiers.all()
        ctx['specs'] = p.specifications.all()
        ctx['tier_form'] = PriceTierForm()
        ctx['spec_form'] = ProductSpecificationForm()
        
        # Stock levels if inventory app exists
        try:
            from apps.inventory.models import StockLevel
            ctx['stock_levels'] = StockLevel.objects.filter(product=p).select_related('warehouse', 'location')
        except Exception:
            ctx['stock_levels'] = []
            
        return ctx

class ProductCreateView(LoginRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'products/product_form.html'

    def form_valid(self, form):
        product = form.save(commit=False)
        if not product.sku:
            product.sku = NumberingSequenceService.generate_next_code('product', custom_prefix='PRD-')
        if not product.barcode:
            product.barcode = ProductService.generate_random_barcode()
        if not hasattr(product, 'company') or not product.company:
            product.company = OrganizationService.get_default_company()
        product.save()
        messages.success(self.request, f"Product '{product.name}' ({product.sku}) created successfully.")
        return redirect('products:product_detail', pk=product.pk)

class ProductUpdateView(LoginRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'products/product_form.html'

    def form_valid(self, form):
        product = form.save()
        messages.success(self.request, f"Product '{product.name}' updated.")
        return redirect('products:product_detail', pk=product.pk)

class ProductCategoryListView(LoginRequiredMixin, ListView):
    model = ProductCategory
    template_name = 'products/category_list.html'
    context_object_name = 'categories'

class ProductCategoryCreateView(LoginRequiredMixin, CreateView):
    model = ProductCategory
    form_class = ProductCategoryForm
    template_name = 'products/category_form.html'
    success_url = reverse_lazy('products:category_list')

class ProductCategoryUpdateView(LoginRequiredMixin, UpdateView):
    model = ProductCategory
    form_class = ProductCategoryForm
    template_name = 'products/category_form.html'
    success_url = reverse_lazy('products:category_list')

class BrandListView(LoginRequiredMixin, ListView):
    model = Brand
    template_name = 'products/brand_list.html'
    context_object_name = 'brands'

class BrandCreateView(LoginRequiredMixin, CreateView):
    model = Brand
    form_class = BrandForm
    template_name = 'products/brand_form.html'
    success_url = reverse_lazy('products:brand_list')

class BrandUpdateView(LoginRequiredMixin, UpdateView):
    model = Brand
    form_class = BrandForm
    template_name = 'products/brand_form.html'
    success_url = reverse_lazy('products:brand_list')

class AddPriceTierView(LoginRequiredMixin, View):
    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        form = PriceTierForm(request.POST)
        if form.is_valid():
            tier = form.save(commit=False)
            tier.product = product
            tier.save()
            messages.success(request, "Price tier added.")
        return redirect('products:product_detail', pk=pk)

class AddProductSpecView(LoginRequiredMixin, View):
    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        form = ProductSpecificationForm(request.POST)
        if form.is_valid():
            spec = form.save(commit=False)
            spec.product = product
            spec.save()
            messages.success(request, "Specification added.")
        return redirect('products:product_detail', pk=pk)
