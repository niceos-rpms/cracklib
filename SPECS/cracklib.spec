%bcond_with  32bit
%global py3_incdir %(python3 -c "import sysconfig; print(sysconfig.get_path('include'))")


Name:           cracklib
Version:        2.10.3
Release:        1%{?dist}
Summary:        A library for checking password strength against cracking
Summary(ru):    Библиотека для проверки паролей на устойчивость к взлому

License:        LGPL-2.1-or-later
URL:            https://github.com/cracklib/cracklib
Source0:        https://github.com/cracklib/cracklib/releases/download/v%{version}/cracklib-%{version}.tar.xz
Source1:        https://github.com/cracklib/cracklib/releases/download/v%{version}/cracklib-words-%{version}.xz
Source2:        pw_dict.hwm
Source3:        pw_dict.pwd
Source4:        pw_dict.pwi

Packager:       NICE SOFT GROUP LLC (ООО "НАЙС СОФТ ГРУПП") 5024245440 <niceos@ncsgp.ru>
Vendor:         NiceSOFT
Distribution:   NiceOS.Core
BugURL:         https://bugs.niceos.ru/
VCS:            https://specs.niceos.ru/rmps/%{name}

%if %{with bootstrap}
BuildRequires:  python3-devel
BuildRequires:  python3-setuptools
BuildRequires:  python3-xml
%endif

# RU: Для кросс-компиляции требуются нативные утилиты генерации словарей.
# EN: Cross-compilation requires native tools to generate dictionaries.
%define BuildRequiresNative %{name}-dicts

Requires:         /usr/bin/ln
Requires(post):   /usr/bin/ln
Requires(postun): /usr/bin/rm
Requires:         cracklib-dicts = %{version}-%{release}

%description
CrackLib is a password strength checking library. It helps prevent users from
choosing weak passwords by comparing them to word lists and applying additional
heuristics to detect easily guessable patterns.

%description -l ru
CrackLib — библиотека для проверки паролей на устойчивость к атакам методом
подбора. Она помогает предотвращать выбор слабых паролей, сравнивая их со
словарями и применяя дополнительные эвристики для выявления легко угадываемых
шаблонов.

%package         dicts
Summary:         Dictionary files for cracklib
Summary(ru):     Словари для библиотеки cracklib
Requires:        %{name} = %{version}-%{release}

%description dicts
This subpackage provides dictionaries used by CrackLib to evaluate password
strength. These files are required for full functionality of password checks.

%description -l ru dicts
Этот подпакет содержит словари, используемые CrackLib для проверки надежности
паролей. Эти файлы необходимы для полноценной работы проверок паролей.

%package         devel
Summary:         Development files for cracklib
Summary(ru):     Файлы разработки для cracklib
Requires:        %{name} = %{version}-%{release}

%description devel
This subpackage contains header files and the unversioned linker symlink needed
to build applications that use the CrackLib library.

%description -l ru devel
Этот подпакет содержит заголовочные файлы и неверсированную ссылку для
линковщика, необходимые для сборки приложений, использующих библиотеку CrackLib.

%package -n      python3-cracklib
Summary:         Python 3 bindings for cracklib
Summary(ru):     Модуль Python 3 для cracklib
Requires:        %{name} = %{version}-%{release}
Requires:        python3
Requires:        python3-libs
Provides:        cracklib-python = %{version}-%{release}

%description -n python3-cracklib
This subpackage provides Python 3 bindings for CrackLib, allowing applications
to perform password strength checks via the CrackLib library.

%description -l ru -n python3-cracklib
Этот подпакет содержит привязки для Python 3 к CrackLib и позволяет выполнять
проверку надежности паролей через библиотеку CrackLib.

%if %{with 32bit}
%package_32bit
%endif

%prep
%autosetup -p1 -n %{name}-%{version}
chmod -R og+rX .
mkdir -p src/dicts
install %{SOURCE1} src/dicts/

%build
export CFLAGS="%{optflags} -DLOCALEDIR=\\\"%{_datadir}/locale\\\""

mkdir -p build64
pushd build64
%configure64 --prefix=/usr \
             --disable-static \
             --with-default-dict=/usr/lib/cracklib/pw_dict
%make_build
popd

%if %{with 32bit}
mkdir -p build32
pushd build32
%configure32 --prefix=/usr \
             --disable-static \
             --without-python \
             --with-default-dict=/usr/lib/cracklib/pw_dict
%make_build
popd
%endif

%install
%make64_install

%if %{with 32bit}
%make32_install
%endif

# --- Python bindings install
pushd build64
./config.status --file=../python/setup.py:../python/setup.py.in
popd

# 1) package_dir: чтобы build_py не искал ../../../../python
sed -i 's|../../../../python|.|g' python/setup.py

# 2) Заголовки: config.h в ../build64, crack.h в ../lib
sed -i 's|include_dirs *= *\["../..", *"../../../lib"\]|include_dirs = ["../build64", "../lib"]|g' python/setup.py

# 3) Библиотека: libcrack для линковки лежит в ../build64/lib/.libs
sed -i 's|library_dirs *= *\["../../lib/.libs"\]|library_dirs = ["../build64/lib/.libs"]|g' python/setup.py

pushd python
export CFLAGS="%{optflags} -DLOCALEDIR=\\\"%{_datadir}/locale\\\""
/usr/bin/python3 setup.py build
/usr/bin/python3 setup.py install --skip-build --root=%{buildroot} --prefix=%{_prefix}
popd

# Remove bytecode caches
find %{buildroot}/usr/lib/python3.*/site-packages/ -name '*.pyc' -delete || true
find %{buildroot}/usr/lib/python3.*/site-packages/ -type d -name '__pycache__' -exec rm -rf {} + || true

chmod 755 ./build64/util/*

rm -f %{buildroot}%{_libdir}/*.la

# RU: Установка словаря слов и распаковка в текстовый файл.
# EN: Install the word list and unpack it into a text file.
install -Dm0644 %{SOURCE1} %{buildroot}%{_datadir}/dict/cracklib-words.xz
xzcat %{SOURCE1} > %{buildroot}%{_datadir}/dict/cracklib-words.txt

# RU: Каталог и предсобранные файлы словаря CrackLib.
# EN: Directory and prebuilt CrackLib dictionary files.
install -d -m0755 %{buildroot}/usr/lib/cracklib
install -Dm0644 %{SOURCE2} %{buildroot}/usr/lib/cracklib/pw_dict.hwm
install -Dm0644 %{SOURCE3} %{buildroot}/usr/lib/cracklib/pw_dict.pwd
install -Dm0644 %{SOURCE4} %{buildroot}/usr/lib/cracklib/pw_dict.pwi

%{_fixperms} %{buildroot}/*

%check
%if 0%{?with_check}
mkdir -p %{_datadir}/%{name}
cp %{buildroot}%{_datadir}/%{name}/* %{_datadir}/%{name}/
make %{?_smp_mflags} test
%endif

%post -p /sbin/ldconfig
%postun -p /sbin/ldconfig

%if %{with 32bit}
%endif

%files
%{_sbindir}/cracklib-*
%{_sbindir}/create-cracklib-dict
%{_datadir}/%{name}/%{name}.magic
%{_libdir}/libcrack.so.*
%{_datadir}/cracklib/cracklib-small
%{_datadir}/locale/*/LC_MESSAGES/*
%{_datadir}/man/man*/*

%files dicts
%{_datadir}/dict/cracklib-words.xz
%{_datadir}/dict/cracklib-words.txt
%dir %{_libdir}/cracklib
%{_libdir}/cracklib/pw_dict.*

%files devel
%{_includedir}/crack.h
%{_includedir}/packer.h
%{_libdir}/libcrack.so

%files -n python3-cracklib
/usr/lib/python3.*/site-packages/_cracklib*.so
/usr/lib/python3.*/site-packages/cracklib.py
/usr/lib/python3.*/site-packages/test_cracklib.py
/usr/lib/python3.*/site-packages/cracklib-%{version}-py3.*.egg-info/


%if %{with 32bit}
%files_32bit
%endif

%changelog
* Tue Jan 07 2025 NiceOS Team <niceos@ncsgp.ru> - 2.10.3-1
- Initial build for NICE OS
  Первая сборка для НАЙС.ОС
