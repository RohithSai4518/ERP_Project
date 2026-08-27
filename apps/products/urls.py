from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    # Products
    path('', views.ProductListView.as_view(), name='product_list'),
    path('create/', views.ProductCreateView.as_view(), name='product_create'),
    path('<int:pk>/', views.ProductDetailView.as_view(), name='product_detail'),
    path('<int:pk>/edit/', views.ProductUpdateView.as_view(), name='product_edit'),
    path('<int:pk>/add-tier/', views.AddPriceTierView.as_view(), name='add_tier'),
    path('<int:pk>/add-spec/', views.AddProductSpecView.as_view(), name='add_spec'),

    # Categories
    path('categories/', views.ProductCategoryListView.as_view(), name='category_list'),
    path('categories/create/', views.ProductCategoryCreateView.as_view(), name='category_create'),
    path('categories/<int:pk>/edit/', views.ProductCategoryUpdateView.as_view(), name='category_edit'),

    # Brands
    path('brands/', views.BrandListView.as_view(), name='brand_list'),
    path('brands/create/', views.BrandCreateView.as_view(), name='brand_create'),
    path('brands/<int:pk>/edit/', views.BrandUpdateView.as_view(), name='brand_edit'),
]
