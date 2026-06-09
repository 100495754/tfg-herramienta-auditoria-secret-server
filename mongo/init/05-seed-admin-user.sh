#!/bin/bash
set -eu

echo ">> Seed de usuario admin en DB: ${MONGO_APP_DB}"

# Hash bcrypt (cost 12) de la contraseña "admin"
ADMIN_HASH='$2b$12$daJ0GG0EaYjnHjq1yZltku3ObIjqWSaJmXffKgC06F6JTQuVUHTCK'

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<EOF
const targetDb = db.getSiblingDB('${MONGO_APP_DB}');
const col = targetDb.getCollection('users');
const adminHash = '${ADMIN_HASH}';

if (col.findOne({ username: 'admin' })) {
  print('[seed-users] Usuario admin ya existe, se omite.');
} else {
  col.insertOne({
    username: 'admin',
    email: 'admin@local.com',
    password_hash: adminHash,
    role: 'admin',
    is_active: true,
    created_at: new Date()
  });
  print('[seed-users] Usuario admin insertado (role=admin).');
}
EOF
