# Installation

Generally, extensions need to be installed into the same Python
environment Salt uses.

This is the SaltStack NG build of the extension. It is published as
wheels on the [GitHub releases page][releases], not on PyPI: the
`saltext.mysql` name on PyPI belongs to the upstream
`salt-extensions/saltext-mysql` project. Replace `<version>` below
with the release you want to install.

:::{tab} State
```yaml+jinja
{%- set version = "<version>" %}
{%- set base = "https://github.com/SaltStackNG/saltext-mysql/releases/download" %}

Install Salt Mysql extension:
  pip.installed:
    - name: {{ base }}/v{{ version }}/saltext_mysql-{{ version }}-py3-none-any.whl
```
:::

:::{tab} Onedir installation
```bash
salt-pip install https://github.com/SaltStackNG/saltext-mysql/releases/download/v<version>/saltext_mysql-<version>-py3-none-any.whl
```
:::

:::{tab} Regular installation
```bash
pip install https://github.com/SaltStackNG/saltext-mysql/releases/download/v<version>/saltext_mysql-<version>-py3-none-any.whl
```

Salt itself is expected to be provided by the environment. If it
should be pip-managed as well, request the `salt` extra:

```bash
pip install 'saltext-mysql[salt] @ https://github.com/SaltStackNG/saltext-mysql/releases/download/v<version>/saltext_mysql-<version>-py3-none-any.whl'
```
:::

:::{hint}
Saltexts are not distributed automatically via the fileserver like
custom modules, they need to be installed on each node you want them
to be available on.
:::

[releases]: https://github.com/SaltStackNG/saltext-mysql/releases
