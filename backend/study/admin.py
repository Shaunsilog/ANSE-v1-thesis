from django.contrib import admin

from .models import MaterialItem, Module, StudyMaterial, Subject


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'link_id', 'created_at')
    search_fields = ('name', 'link_id', 'user__username')


class StudyMaterialInline(admin.TabularInline):
    model = StudyMaterial
    extra = 0


class MaterialItemInline(admin.TabularInline):
    model = MaterialItem
    extra = 0


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'created_at')
    search_fields = ('name', 'subject__name')
    inlines = [StudyMaterialInline, MaterialItemInline]
