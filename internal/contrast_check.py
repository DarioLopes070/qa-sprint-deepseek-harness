# WCAG relative luminance per https://www.w3.org/TR/WCAG21/#dfn-relative-luminance
def luminance(hex_color):
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16) / 255
    g = int(hex_color[2:4], 16) / 255
    b = int(hex_color[4:6], 16) / 255
    def lin(c):
        return c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4
    return 0.2126*lin(r) + 0.7152*lin(g) + 0.0722*lin(b)

def contrast(c1, c2):
    l1 = luminance(c1); l2 = luminance(c2)
    return (max(l1,l2) + 0.05) / (min(l1,l2) + 0.05)

colors = {
    # Light
    'bg': '#f8f9fa', 'fg': '#212529', 'fg-muted': '#495057', 'card': '#ffffff', 'border': '#dee2e6',
    'primary': '#0d6efd', 'primary-hover': '#0b5ed7', 'primary-text': '#ffffff',
    'secondary': '#6c757d', 'secondary-hover': '#5c636a', 'secondary-text': '#ffffff',
    'danger': '#dc3545', 'danger-hover': '#bb2d3b', 'danger-text': '#ffffff',
    'success': '#198754', 'success-text': '#ffffff',
    'flash-success-bg': '#d4edda', 'flash-success-fg': '#155724',
    'flash-danger-bg': '#f8d7da', 'flash-danger-fg': '#721c24',
    'flash-warning-bg': '#fff3cd', 'flash-warning-fg': '#856404',
    'badge-bg': '#e9ecef', 'badge-fg': '#212529',
    'table-header-bg': '#f8f9fa', 'table-row-hover': '#f8f9fa',
    'input-bg': '#ffffff', 'input-border': '#ced4da', 'focus-ring': '#0d6efd',
    'btn-focus-ring': '#212529',
    # Dark
    'dark-bg': '#121212', 'dark-fg': '#e9ecef', 'dark-muted': '#adb5bd',
    'dark-card': '#1e1e1e', 'dark-border': '#343a40',
    'dark-primary': '#4dabf7', 'dark-primary-hover': '#339af0', 'dark-primary-text': '#121212',
    'dark-secondary': '#868e96', 'dark-secondary-hover': '#adb5bd', 'dark-secondary-text': '#121212',
    'dark-danger': '#f08080', 'dark-danger-hover': '#fa5252', 'dark-danger-text': '#121212',
    'dark-success': '#69db7c', 'dark-success-text': '#121212',
    'dark-focus-ring': '#4dabf7',
    'dark-btn-focus-ring': '#000000',
    'dark-flash-success-bg': '#1e3a2e', 'dark-flash-success-fg': '#69db7c',
    'dark-flash-danger-bg': '#3a1e1e', 'dark-flash-danger-fg': '#f08080',
    'dark-flash-warning-bg': '#3a2e1e', 'dark-flash-warning-fg': '#ffd43b',
    'dark-badge-bg': '#343a40', 'dark-badge-fg': '#e9ecef',
    'dark-table-header-bg': '#2d2d2d', 'dark-table-row-hover': '#2a2a2a',
    'dark-input-bg': '#2d2d2d', 'dark-input-border': '#495057',
}

pairs = [
    ('Body text', 'fg', 'bg', 'light', 'body', 'normal', 4.5),
    ('Muted text', 'fg-muted', 'bg', 'light', 'body', 'muted', 4.5),
    ('Card text', 'fg', 'card', 'light', 'card', 'normal', 4.5),
    ('Link/nav', 'fg-muted', 'card', 'light', 'nav', 'normal', 4.5),
    ('Primary btn', 'primary-text', 'primary', 'light', 'btn-primary', 'normal', 4.5),
    ('Primary btn hover', 'primary-text', 'primary-hover', 'light', 'btn-primary', 'hover', 4.5),
    ('Secondary btn', 'secondary-text', 'secondary', 'light', 'btn-secondary', 'normal', 4.5),
    ('Secondary btn hover', 'secondary-text', 'secondary-hover', 'light', 'btn-secondary', 'hover', 4.5),
    ('Danger btn', 'danger-text', 'danger', 'light', 'btn-danger', 'normal', 4.5),
    ('Danger btn hover', 'danger-text', 'danger-hover', 'light', 'btn-danger', 'hover', 4.5),
    ('Success btn', 'success-text', 'success', 'light', 'btn-success', 'normal', 4.5),
    ('Badge', 'badge-fg', 'badge-bg', 'light', 'badge', 'normal', 4.5),
    ('Flash success', 'flash-success-fg', 'flash-success-bg', 'light', 'flash', 'success', 4.5),
    ('Flash danger', 'flash-danger-fg', 'flash-danger-bg', 'light', 'flash', 'danger', 4.5),
    ('Flash warning', 'flash-warning-fg', 'flash-warning-bg', 'light', 'flash', 'warning', 4.5),
    ('Focus ring on page', 'focus-ring', 'bg', 'light', 'focus', 'visible', 3.0),
    ('Focus ring on card', 'focus-ring', 'card', 'light', 'focus', 'visible', 3.0),
    ('Primary btn focus ring', 'btn-focus-ring', 'primary', 'light', 'btn-primary', 'focus', 3.0),
    ('Secondary btn focus ring', 'btn-focus-ring', 'secondary', 'light', 'btn-secondary', 'focus', 3.0),
    ('Danger btn focus ring', 'btn-focus-ring', 'danger', 'light', 'btn-danger', 'focus', 3.0),
    ('Dark body', 'dark-fg', 'dark-bg', 'dark', 'body', 'normal', 4.5),
    ('Dark muted', 'dark-muted', 'dark-bg', 'dark', 'body', 'muted', 4.5),
    ('Dark card', 'dark-fg', 'dark-card', 'dark', 'card', 'normal', 4.5),
    ('Dark link/nav', 'dark-primary', 'dark-card', 'dark', 'nav', 'normal', 4.5),
    ('Dark primary btn', 'dark-primary-text', 'dark-primary', 'dark', 'btn-primary', 'normal', 4.5),
    ('Dark primary btn hover', 'dark-primary-text', 'dark-primary-hover', 'dark', 'btn-primary', 'hover', 4.5),
    ('Dark secondary btn', 'dark-secondary-text', 'dark-secondary', 'dark', 'btn-secondary', 'normal', 4.5),
    ('Dark secondary btn hover', 'dark-secondary-text', 'dark-secondary-hover', 'dark', 'btn-secondary', 'hover', 4.5),
    ('Dark danger btn', 'dark-danger-text', 'dark-danger', 'dark', 'btn-danger', 'normal', 4.5),
    ('Dark danger btn hover', 'dark-danger-text', 'dark-danger-hover', 'dark', 'btn-danger', 'hover', 4.5),
    ('Dark success btn', 'dark-success-text', 'dark-success', 'dark', 'btn-success', 'normal', 4.5),
    ('Dark badge', 'dark-badge-fg', 'dark-badge-bg', 'dark', 'badge', 'normal', 4.5),
    ('Dark flash success', 'dark-flash-success-fg', 'dark-flash-success-bg', 'dark', 'flash', 'success', 4.5),
    ('Dark flash danger', 'dark-flash-danger-fg', 'dark-flash-danger-bg', 'dark', 'flash', 'danger', 4.5),
    ('Dark flash warning', 'dark-flash-warning-fg', 'dark-flash-warning-bg', 'dark', 'flash', 'warning', 4.5),
    ('Dark focus ring page', 'dark-focus-ring', 'dark-bg', 'dark', 'focus', 'visible', 3.0),
    ('Dark focus ring card', 'dark-focus-ring', 'dark-card', 'dark', 'focus', 'visible', 3.0),
    ('Dark primary btn focus ring', 'dark-btn-focus-ring', 'dark-primary', 'dark', 'btn-primary', 'focus', 3.0),
    ('Dark secondary btn focus ring', 'dark-btn-focus-ring', 'dark-secondary', 'dark', 'btn-secondary', 'focus', 3.0),
    ('Dark danger btn focus ring', 'dark-btn-focus-ring', 'dark-danger', 'dark', 'btn-danger', 'focus', 3.0),
]

print('{:<38s} {:>12s} {:>12s} {:>6s} {:<18s} {:<8s} {:>6s} {:>4s}'.format(
    'Component', 'FG', 'BG', 'Theme', 'Element', 'State', 'Ratio', 'Pass'))
print('-' * 110)

count = 0
for name, fg, bg, theme, component, state, threshold in pairs:
    c = contrast(colors[fg], colors[bg])
    ok = 'PASS' if c >= threshold else 'FAIL'
    print('{:<38s} {:>12s} {:>12s} {:>6s} {:<18s} {:<8s} {:>5.2f}:1 {}'.format(
        name, colors[fg], colors[bg], theme, component, state, c, ok))
    count += 1

print()
print(f'Total comparisons: {count}')
print()
print('WCAG 1.4.3 AA: 4.5:1 normal text, 3:1 large text (18pt+/14pt+ bold)')
print('WCAG 1.4.11 AA: 3:1 non-text contrast (UI components, focus indicators)')
print('WCAG 2.4.7: Focus visible (indicator required); 1.4.11 governs its contrast ratio.')
print('Script measures listed pairs only; does NOT claim full WCAG conformance.')