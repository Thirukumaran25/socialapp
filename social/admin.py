from django.contrib import admin
from .models import *

# Register your models here.

class ExperienceInline(admin.TabularInline):
    model = Experience
    extra = 1 
class SkillInline(admin.TabularInline):
    model = Skill
    extra = 3

@admin.register(ProfessionalProfile)
class ProfessionalProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'headline', 'location', 'created_at')
    search_fields = ('full_name', 'headline', 'about_text')
    list_filter = ('created_at', 'location')
    inlines = [ExperienceInline, SkillInline]


admin.site.register(Post)

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'company_name', 'job_type', 'created_at')
    search_fields = ('title', 'company_name', 'location')
    list_filter = ('job_type', 'created_at')