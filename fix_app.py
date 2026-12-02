with open('src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

old = """              <Route element={<RutaPorRol roles={['Administrador']} />}>
                <Route path="/pagos" element={<Pagos />} />
                <Route path="/configuracion" element={<Configuracion />} />
              </Route>"""

new = """              <Route element={<RutaPorRol roles={['Administrador']} />}>
                <Route path="/pagos" element={<Pagos />} />
                <Route path="/configuracion" element={<Configuracion />} />
                <Route path="/dashboard/premium" element={<DashboardPremium />} />
                <Route path="/dashboard/ficha360/:tipo/:id" element={<Ficha360 />} />
                <Route path="/dashboard/autos-cortesia" element={<AutosCortesia />} />
                <Route path="/dashboard/recordatorios" element={<Recordatorios />} />
                <Route path="/reportes" element={<Reportes />} />
              </Route>"""

content = content.replace(old, new)
with open('src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
print('Routes added')