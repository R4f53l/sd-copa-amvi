"""Recursos de formulário compartilhados pelos contextos delimitados."""

from django import forms


class BootstrapFormMixin:
    """
    Adiciona classes CSS do Bootstrap 5 aos campos do formulário.

    Formulários que adicionam campos depois de ``__init__`` precisam chamar
    ``apply_bootstrap_classes()`` novamente quando esses campos existirem.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap_classes()

    def apply_bootstrap_classes(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.HiddenInput):
                continue
            if isinstance(
                widget,
                (
                    forms.CheckboxInput,
                    forms.CheckboxSelectMultiple,
                    forms.RadioSelect,
                ),
            ):
                css_class = "form-check-input"
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css_class = "form-select"
            else:
                css_class = "form-control"
            classes = widget.attrs.get("class", "").split()
            if css_class not in classes:
                classes.append(css_class)
            widget.attrs["class"] = " ".join(classes)
