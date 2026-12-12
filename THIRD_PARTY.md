# Компоненты McSkill Touch и их лицензии

Код оболочки Ubuntu Touch, средства сборки и адаптер EGL `gpu/lib/display.so` распространяются под MIT. Copyright (c) 2026 SovaDev. Исходный код адаптера находится в [display.c](app/gpu/source/display.c), условия — в [LICENSE](LICENSE). В Click-пакете тот же текст MIT лежит в `gpu/licenses/bridge.txt`.

## Что входит в пакет `arm64`

Пути к файлам в таблице указаны от корня Click-пакета, которому в репозитории соответствует каталог `app/`. Ссылки «Исходники» ведут к описаниям точных версий исходных пакетов Ubuntu 24.04. Каждый `.dsc` содержит имена и контрольные суммы исходного архива и изменений Debian/Ubuntu.

| Файл в Click | Бинарный пакет Ubuntu и версия | Авторы и условия | Исходники и уведомления |
| --- | --- | --- | --- |
| `bundle/bin/Xvfb` | `xvfb` `2:21.1.12-1ubuntu1.9` | Авторы X.Org, X Consortium и XFree86. У отдельных частей X-сервера свои правообладатели и варианты MIT/X11 и BSD. | [Исходники xorg-server](https://snapshot.ubuntu.com/ubuntu/20261212T000000Z/pool/main/x/xorg-server/xorg-server_21.1.12-1ubuntu1.9.dsc) · [Уведомления X-сервера](app/bundle/share/doc/xvfb/copyright) |
| `bundle/bin/evilwm` | `evilwm` `1.4.2-1` | Свободный оконный менеджер Ciaran Anscomb. Содержит код aewm Decklin Foster и 9wm David Hogan. Условия AEWM и 9wm. | [Исходники evilwm](https://snapshot.ubuntu.com/ubuntu/20261212T000000Z/pool/universe/e/evilwm/evilwm_1.4.2-1.dsc) · [Условия AEWM и 9wm](app/bundle/share/doc/evilwm/copyright) |
| `vendor/lib/libOpenGL.so.0` | `libopengl0` `1.7.0-1build1` | NVIDIA Corporation и участники libglvnd. Основной код MIT. Для uthash действует BSD-1-Clause, для ряда заголовков Khronos — Apache-2.0. | [Исходники libglvnd](https://snapshot.ubuntu.com/ubuntu/20261212T000000Z/pool/main/libg/libglvnd/libglvnd_1.7.0-1build1.dsc) · [Уведомления libglvnd](app/vendor/licenses/libopengl0.txt) |
| `vendor/lib/libxcb-cursor.so.0` | `libxcb-cursor0` `0.1.4-1build1` | Michael Stapelberg и Keith Packard. Вариант MIT/X с условием об использовании имён авторов. | [Исходники xcb-util-cursor](https://snapshot.ubuntu.com/ubuntu/20261212T000000Z/pool/universe/x/xcb-util-cursor/xcb-util-cursor_0.1.4-1build1.dsc) · [Уведомление xcb-util-cursor](app/vendor/licenses/libxcb-cursor0.txt) |
| `gpu/bin/virgl_test_server`, `gpu/lib/libvirglrenderer.so.1` | `virgl-server`, `libvirglrenderer1`, оба `1.0.0-1ubuntu2` | Red Hat, Collabora, Chromium и авторы Mesa и VirGL. Основной код MIT. Для отдельных частей действуют Boost Software License 1.0, варианты BSD и Apache-2.0. | [Исходники virglrenderer](https://snapshot.ubuntu.com/ubuntu/20261212T000000Z/pool/main/v/virglrenderer/virglrenderer_1.0.0-1ubuntu2.dsc) · [Уведомления сервера](app/gpu/licenses/virgl-server.txt) · [Уведомления библиотеки](app/gpu/licenses/libvirglrenderer1.txt) |

## Дополнения к уведомлениям дистрибутива

В README версии evilwm 1.4.2 указаны `Copyright (C) 1999-2022 Ciaran Anscomb <evilwm@6809.org.uk>` и `Copyright (c) 1998-2000 Decklin Foster.` Производный код 9wm — `Copyright (c) 1994 by David Hogan.` В поставке используется исполняемый файл Ubuntu. Полные условия AEWM и 9wm приложены в `bundle/share/doc/evilwm/copyright`.

В `cursor/load_cursor.c` из xcb-util-cursor применяются обе строки `Copyright © 2013 Michael Stapelberg` и `Copyright © 2002 Keith Packard`. Сохранённый текст лицензии находится в `vendor/licenses/libxcb-cursor0.txt`.

Исходники virglrenderer 1.0.0 включают код Mesa, XXHash и заголовки Vulkan. Для кода VirGL и Mesa применяются уведомления в `gpu/licenses/`, включая BSD-3-Clause для iovec (Copyright (C) 2002 Michael Ringgaard) и Boost Software License 1.0 для обёрток потоков C11 (Copyright 2012 yohhoy). Дополнительные строки из исходного дерева и условия xxHash и Apache-2.0 приведены ниже. [Лицензия virglrenderer 1.0.0](https://gitlab.freedesktop.org/virgl/virglrenderer/-/blob/1.0.0/COPYING)

## Сборка и передача копий

При распространении Click-пакета сохраняйте этот документ, уведомления в `bundle/share/doc/`, `vendor/licenses/` и `gpu/licenses/` и текст MIT для кода SovaDev. При распространении исходников сохраняйте уведомления в самих файлах. Условия и отказы от гарантий правообладателей приведены в приложенных текстах. Для самостоятельно полученных исходных архивов применяются также лицензии соответствующих исходных файлов, документации и сценариев сборки.

[fetch-display.py](tools/fetch-display.py) извлекает Xvfb и evilwm из проверенных бинарных пакетов Ubuntu. [build-libs.sh](app/vendor/build-libs.sh) извлекает две клиентские библиотеки и проверяет SHA-256. [build.py](app/gpu/source/build.py) получает готовые компоненты VirGL из Ubuntu и собирает `display.so` из исходного файла проекта. Чтобы получить исходники любой версии из таблицы вместе с патчами дистрибутива, в среде Debian/Ubuntu с `devscripts` используйте `dget -x URL`, передав ссылку на её `.dsc`.

## Компоненты, загружаемые при использовании

Лаунчер McSkill, Java-комплекты McSkill, Minecraft и файлы игровых сборок устанавливаются через официальный канал McSkill. Они распространяются на условиях своих правообладателей отдельно от Click-пакета и репозитория. Названия и обозначения McSkill и Minecraft принадлежат соответствующим правообладателям. Qt, Lomiri, Python, Mesa и библиотеки драйвера устройства предоставляет установленная система. [Официальная загрузка McSkill](https://mcskill.net/start) · [Minecraft EULA](https://www.minecraft.net/en-us/eula)

## Уведомления из дерева исходников virglrenderer 1.0.0

```text
Copyright (C) 1999-2008  Brian Paul   All Rights Reserved.
Copyright (C) 2002 Michael Ringgaard. All rights reserved.
Copyright (c) 2008 VMware, Inc.
Copyright (C) 2009  VMware, Inc.  All Rights Reserved.
Copyright (C) 2012-2016, Yann Collet.
Copyright (C) 2013 Red Hat
Copyright (C) 2014 Red Hat Inc.
Copyright (C) 2015 Red Hat Inc.
Copyright (C) 2016 Red Hat Inc.
Copyright (C) 2018 Chromium.
Copyright (C) 2018 Collabora Ltd
Copyright (C) 2019 Chromium.
Copyright (C) 2019 Red Hat Inc.
Copyright (C) 2020 Chromium
Copyright (C) 2020 Chromium.
Copyright (C) 2022 Collabora Ltd
Copyright (C) 2022 Kylin Software Co., Ltd.
Copyright 1999-2006 Brian Paul
Copyright 2006 VMware, Inc., Bismarck, ND. USA.
Copyright 2007 VMware, Inc.
Copyright 2007-2008 VMware, Inc.
Copyright 2007-2013 VMware, Inc.
Copyright 2008 Dennis Smit
Copyright 2008 VMware, Inc.
Copyright 2008 VMware, Inc.  All rights reserved.
Copyright 2008 VMware, Inc.  All rights Reserved.
Copyright 2008-2010 VMware, Inc.
Copyright 2009 Marek Olšák <maraeo@gmail.com>
Copyright 2009 Younes Manton.
Copyright 2009-2010 VMware, Inc.
Copyright 2009-2010 Vmware, Inc.
Copyright 2010 Luca Barbieri
Copyright 2010 VMware, Inc.
Copyright 2012 Google, Inc
Copyright 2012 VMware, Inc.
Copyright 2014 VMware, Inc.
Copyright 2014, 2015 Red Hat.
Copyright 2014-2023 The Khronos Group Inc.
Copyright 2015-2016 Collabora Ltd.
Copyright 2015-2023 The Khronos Group Inc.
Copyright 2019 Intel Corporation
Copyright 2020 Chromium
Copyright 2020 Google LLC
Copyright 2021 Google LLC
Copyright 2022 Collabora Ltd.
Copyright 2022 Google LLC
Copyright 2022 Younes Manton.
Copyright 2023 Collabora, Ltd.
Copyright © 1988-2004 Keith Packard and Bart Massey.
Copyright © 2009,2012 Intel Corporation
Copyright © 2010 Intel Corporation
Copyright © 2010 Valve Software
Copyright © 2012 Collabora, Ltd.
Copyright © 2014 Intel Corporation
```

### xxHash, BSD 2-Clause

```text
xxHash - Extremely Fast Hash algorithm
   Header File
   Copyright (C) 2012-2016, Yann Collet.

   BSD 2-Clause License (http://www.opensource.org/licenses/bsd-license.php)

   Redistribution and use in source and binary forms, with or without
   modification, are permitted provided that the following conditions are
   met:

       * Redistributions of source code must retain the above copyright
   notice, this list of conditions and the following disclaimer.
       * Redistributions in binary form must reproduce the above
   copyright notice, this list of conditions and the following disclaimer
   in the documentation and/or other materials provided with the
   distribution.

   THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
   "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
   LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
   A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
   OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
   SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
   LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
   DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
   THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
   (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
   OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

### Apache License, Version 2.0

```text
Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```
